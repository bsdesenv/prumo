# Para quem mantém o kit

Este arquivo é para quem muda o próprio kit. Para instalar e usar, o [`README.md`](../README.md) basta;
para entender como as peças funcionam, a [`DOCUMENTACAO.md`](DOCUMENTACAO.md).

O kit tem repositório **próprio**, `github.com/bsdesenv/prumo`, com histórico, diff e tag por
versão. Mora fora do repositório de qualquer projeto, e cada projeto recebe só o resultado da
instalação: é o que impede o material do kit de entrar no commit de quem o usa.

O prumo serve a qualquer stack: ele não depende de uma linguagem nem de um framework.
A trava de comandos ainda traz os que apagam o banco no Laravel, e não os de outras stacks.

## A regra que sustenta o kit

**Nada de outro projeto nem dado pessoal entra aqui.** Nem nome de sistema, de cliente, de entidade,
de método ou de tabela, nem e-mail ou caminho de uma máquina. O que é específico de um projeto vira
lacuna a preencher na instalação. A regra é condição, não higiene: o que se commita aqui sai da
máquina, e o que já saiu não se recolhe.

**E a contrapartida, na hora de instalar: quem se acomoda é o kit.** A estrutura de pastas, a
convenção de nome e o jeito de fazer do projeto mandam; o kit chega como hóspede e preenche as
lacunas com o que achou lá. Fora de `spec/`, `.claude/` e `docs/plans/`, que são o contrato do
próprio ambiente, nenhum caminho daqui é obrigatório. E peça sem alvo real — verificador sem o que
verificar, skill sem procedimento possível, checagem sobre pasta que não existe — **não se
instala**: não reprova nada e dá sensação de cobertura, que é pior que a ausência declarada.

### A trava de genérico

Quem segura a regra é o `verificar-generico.sh`, que só existe no kit e não vai aos projetos. A verificação antes era um grep à mão, e falhou duas vezes: um agente de review com o vocabulário de um projeto ficou aqui até alguém conferir, e o nome de um cliente entrou num parecer em 17/11.

| Camada | O que acusa | Lista |
|---|---|---|
| Padrões | E-mail fora de domínio de exemplo; pasta pessoal com nome de usuário (`/home/<nome>/`, `/Users/<nome>/`, `C:\Users\<nome>`); pasta de projeto no servidor (`/var/www/<pasta>`); segredo (chave de nuvem, token do GitHub e do npm, chave privada, JWT, senha dentro de URL); CPF, CNPJ e celular; domínio de órgão público (`.gov.br`, `.edu.br`, `.jus.br` e afins); na mensagem de commit, também a marca de ferramenta de IA | Nenhuma: vale em qualquer máquina e no CI |
| Termos | Nomes de projetos, de clientes, de instituições e de pessoas, e-mails e caminhos desta máquina | Local, fora do repositório, porque lista dentro do kit seria o próprio vazamento |
| Vizinhos | Projeto ao lado do kit que a lista não cobre: o nome da pasta, os grupos e o repositório de cada remoto dela e o nome do `composer.json` e do `package.json` | A mesma lista local, com `git config prumo.vizinhos <pasta dos projetos>` |

Onde ela roda:

- **No commit e no push**, pelos hooks do kit em `.githooks/`: o `pre-commit` confere a árvore que vai ao commit, o `commit-msg`, a mensagem, e o `pre-push`, a mensagem e a árvore de cada commit que o remoto ainda não tem, e o corpo de toda tag anotada que sobe (a ref do remoto é que decide, não o nome local). O repositório é público, e o commit publica o trecho mesmo que o seguinte o tire: o `pre-push` pega o commit feito com `--no-verify` ou noutra máquina. Ligue uma vez por clone: `git config core.hooksPath .githooks`.
- **No CI, a cada push e PR**: a árvore inteira, e a mensagem e a árvore de cada commit novo, só com a camada de padrões.
- **No prepack**, pelo `manutencao/gerar-historico.py`: cada versão das peças que o pacote levaria passa pela trava, no caminho de origem dela. Versão atual com achado para o empacotamento. Versão antiga com achado também para, até o hash dela entrar em `manutencao/historico-retido`: o hash fica no histórico, e o conteúdo não vai ao pacote.
- **À mão**: `sh manutencao/verificar-generico.sh` confere a árvore; `--mensagem ARQUIVO`, uma mensagem como o git a entrega ao `commit-msg` (sem as linhas `#`); `--mensagem-crua ARQUIVO`, uma mensagem guardada, sem filtro (o corpo de uma tag); `--commits FAIXA...`, a mensagem crua e a árvore de cada commit da faixa, os de merge incluídos (argumentos do `git rev-list`); `--commit REV`, a árvore de um commit, com as exceções que ele trazia; `--historico [PASTA]`, as versões que o `historico/` gerado leva; `--tem-lista`, se a lista de termos é usável (sai 0 ou 2, sem imprimir nada).

**A lista local.** Uma expressão regular por linha, sem diferença de caixa, e `#` comenta. Termo específico, nunca palavra comum: "cenário", por exemplo, é palavra do kit inteiro. Ela mora fora do repositório e só é apontada pela chave `git config --global prumo.termos <arquivo>`, que vale na máquina inteira e costuma persistir, inclusive num container. Sem a chave, com caminho inexistente, ilegível ou sem linha útil, a trava recusa com saída 2 em todo modo: não confere pela metade. O `PRUMO_SO_PADROES=1` confere só a camada de padrões, e só no CI de pull request (`GITHUB_ACTIONS=true` e `GITHUB_EVENT_NAME=pull_request`); fora dele, sai 2.

**Os vizinhos.** Com `git config prumo.vizinhos <pasta dos projetos>`, cada pasta ao lado do kit tem de estar coberta pela lista: o nome dela, os grupos e o repositório de cada remoto e o nome do `composer.json` e do `package.json`. Projeto novo que aparece ali barra o commit e o push até ganhar um termo, e a saída diz qual nome falta. Palavra comum que viria de um esqueleto, e que barraria o próprio texto do kit, se declara na lista com a linha `# genérico: <nome>`, que não vira termo. Assim a lista não depende de alguém lembrar de cada projeto novo.

**Exceção legítima** vai em `verificar-generico.permitidos`, no formato `<arquivo, aceita glob>:<ERE do trecho permitido>`, com um comentário dizendo por quê. A exceção cala só o trecho que a ERE casa: o resto da linha passa pela trava de novo, e um termo ao lado do endereço do kit continua acusado. Por isso a ERE descreve o trecho, nunca a linha: com `.*` na ponta, ou casando a linha vazia, ela isentaria tudo ao lado, e a trava a recusa com saída 2. As de hoje: o e-mail da marca de IA e o de uma coautoria humana no harness do `commit-msg`, um usuário de mentira num teste, o endereço do próprio kit, o domínio do site e o titular do copyright. O arquivo é público como o resto: exceção nunca nomeia o que a lista protege.

## Template contra instância

A fronteira do kit é **template contra instância**: quase tudo aqui é o esqueleto de algo que, no
projeto, existe preenchido, e instância nunca se sobrescreve. A tabela peça a peça, as cópias
diretas e as peças que só se instalam com alvo estão na
[seção 15 da documentação](DOCUMENTACAO.md#15-template-contra-instância-a-regra-que-evita-o-desastre).
O mapa de arquivos do kit está na [seção 20](DOCUMENTACAO.md#20-mapa-de-arquivos-do-kit).

O que importa a quem mantém: **os executores não são opcionais.** Sem `mecanico.md` e `pleno.md`, a
tabela de `roteamento.md` promete um executor que não existe, e toda tarefa trivial roda no modelo
principal. Isso passou despercebido por semanas em dois projetos: é o defeito mais caro que este kit
já produziu, e o mais invisível.

## Ao alterar o kit

Cada projeto tem cópias instaladas que **não** se atualizam sozinhas. Alterar aqui não propaga.

**Ao acrescentar uma peça**, registre no mesmo commit por onde ela chega aos projetos: cópia direta
no `maquina.json`, que o `atualizar.py` lê; instância na lista do passo 2 e na tabela do passo 4 do
`ATUALIZAR.md`; hook com a fiação no `pecas/claude/settings.json`, que o `atualizar.py` cobra. Peça nova
sem esse registro nunca chega aos projetos que já existem: a atualização não sabe que ela existe. E
régua nova (verificador, hook) **nasce com fixture nos dois sentidos**, `reprova-*` e `passa-*`: no
projeto de origem, dois verificadores nasceram sem fixture e precisaram de quatro correções no mesmo
dia.

**Prove aqui.** `sh testar.sh` roda todo `*.test.py`, `*.test.sh` e `*.test.mjs` do kit, o mesmo
que o CI roda a cada push, também no `python3` 3.8. Entre eles, o `instalacao.test.sh` prova a porta
de instalação sem o agente, num projeto de fixture; o `atualizacao-pacote.test.sh` instala pelo tarball
da tag anterior e prova o `atualizar --aplicar` pelo tarball de agora (no CI, pede `fetch-depth: 0`); e
o `verificar-links.test.py` confere que a doc
não aponta para arquivo ou seção que não existe. Harness novo entra sozinho no `testar.sh`, pelo
nome.

**Mudança que mexe no comportamento do agente** (roteamento, esforço, instrução, roteiro) passa
também pela avaliação: `python3 manutencao/avaliacao/avaliar.py estimar`, `rodar` e `comparar` contra a rodada
anterior, com o custo aprovado antes de rodar. A rodada gasta a mesma cota da assinatura que a
sessão interativa.

**Prove num projeto.** Aplique pelo `ATUALIZAR.md` no projeto aberto e passe o portão do passo 6
lá, antes do commit aqui. Foi aplicando o kit a um projeto, em 28/09/2026, que apareceram o
medidor contando em dobro e a régua que se desligava sob `LC_ALL=C`.

**Propague projeto a projeto**, pelo `ATUALIZAR.md`, quando fizer sentido para cada um, em vez de
sair sincronizando todos de uma vez. E **nunca** pelo `COMO-REPLICAR`, que é o atalho que parece
eficiente e apaga a calibração daquele projeto.

**Agentes têm uma fonte só.** Edite `manutencao/agentes/<nome>.md` (o corpo, com os blocos `<!--so claude-->` e
`<!--so opencode-->` para o que vale num runtime só) e `manutencao/agentes/frontmatter/<runtime>/<nome>.yml` (o
cabeçalho que o runtime lê). Depois rode `python3 manutencao/gerar-agentes.py`. Nunca edite
`pecas/claude/agents/` nem `pecas/opencode/agents/` à mão: o `tests/agentes.test.py` falha se a cópia não bater com a fonte.

**As demonstrações do site são saída real.** Os terminais da página (a trava, o commit barrado, o
portão de entrega, o plano e o instalador) saem do `python3 manutencao/gerar-demonstracoes.py`, que roda
cada peça num projeto descartável, com fixture ou dado sintético. Mudou a mensagem de uma peça, rode o
gerador no mesmo commit: o `tests/site.test.sh` falha quando a página mostra o que a peça já não imprime.
A imagem de compartilhamento (`docs/site/img/cartao.png`) sai do `python3 manutencao/gerar-cartao-png.py`,
com o logo e as fontes do site; as fontes moram em `docs/site/fontes/`, com as licenças OFL ao lado.

## Lançar uma versão

Cada versão é uma tag `vX.Y.Z` e uma seção do [`CHANGELOG.md`](../CHANGELOG.md), escrita para quem
atualiza: o que muda no projeto e o que ele precisa fazer. O commit da versão leva a seção nova, e a
tag sai nele. Depois do push, o CI roda duas vezes, no `main` e na tag: a versão só está lançada com
as duas verdes. É da tag que o `aviso-kit` dos projetos parte para dizer que há versão nova.

**O commit da versão** leva, todos na versão nova:

1. o `version` do `package.json`, e o título `## vX.Y.Z (dd/mm/aaaa)` no lugar de "Não lançado";
2. cada `npx @bsdesenv/prumo@X.Y.Z` das docs, do shim e do site, e a abertura `vX.Y.Z` no terminal
   do site;
3. o `PROBLEMAS.md` e a imagem do terminal, refeitos: `python3 problemas.py --markdown > PROBLEMAS.md` e
   `python3 manutencao/gerar-instalador-png.py`, que gera a imagem a partir do terminal do site e grava
   nela a versão.

Ninguém precisa lembrar disso: o `verificar-versao.sh` confere os três, diz arquivo e linha do que
ficou para trás, e roda no `pre-push` da tag, antes de ela existir no remoto, e de novo no
`publicar.yml`, antes do npm. Para conferir antes da tag: `sh manutencao/verificar-versao.sh vX.Y.Z`.

**Antes da tag, na máquina que tem a lista local**, rode `python3 manutencao/gerar-historico.py` e
`sh manutencao/verificar-generico.sh --historico`, e os dois têm de sair 0. O primeiro é o mesmo
prepack que o CI roda: confere com a lista a versão atual de cada peça e o texto antigo que vai ao
pacote (o das instâncias e o do `pre-commit`). O segundo confere o `historico/`
que ele gerou. O pacote é público e a história guarda o que a árvore de hoje já não tem. O CI publica
sem a lista, então a camada de termos do histórico só roda aqui. Versão antiga acusada vai a
`manutencao/historico-retido`, na linha que o gerador imprime, num commit antes da tag. A lista não
vai ao CI como segredo: a publicação continua sem segredo guardado. Para provar o tarball à mão, use
`npm pack --ignore-scripts=false`: com `ignore-scripts` ligado no `~/.npmrc`, o `npm pack` pula o
prepack e empacota o `historico/` que estiver na pasta, mesmo velho. Esse pacote nunca chega ao
registro: o `package.json` exige proveniência (`publishConfig.provenance`), e o `npm publish` fora do
CI para com `EUSAGE` antes de enviar nada. Só o `publicar.yml`, num clone novo, publica.
