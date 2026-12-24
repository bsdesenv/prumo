# O pacote leva só o texto antigo que alguém lê

> 24/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 24/12/2026 (aprovado no mesmo dia) · devs: 1 ·
> Lema: tirar o peso morto, e não comprimi-lo. Nasce da pendência "o historico/ que para de crescer", que o dono pôs à frente da 1.8.0 em 24/12/2026.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.
> O código está pronto no ramo local `ensaio/241226`, num commit só, sobre o desenv `28074c4`. Vem ao desenv depois da aprovação.

pode sair: sim — nenhum comando, nenhuma peça e nenhum arquivo do projeto instalado muda. Muda só o que o pacote do npm carrega. Sai na 1.8.0.

## Contexto

O pacote do npm leva, na pasta `historico/`, o texto de toda versão que cada peça do kit já teve. São 795 textos e 4,87 MB, dos 5,90 MB do pacote de hoje. O limite do teste já subiu quatro vezes, até 6 MiB (6,29 MB), e sobra 0,39 MB: em dois dias o pacote cresceu 0,60 MB.

O texto antigo só tem dois leitores no código:

- **o `remover`**, que compara a cópia do projeto com cada versão dos 36 modelos que a instalação preenche (`versoes_da_instancia`, em `instalador/remocao.py`);
- **a migração das listas do `pre-commit`**, que acha de que versão saiu a cópia do projeto (`base_do_hook`, em `instalador/borda/migracao.py`).

Isso dá 159 textos e 0,40 MB. Os outros 636 textos, 4,40 MB, ninguém lê: das peças comuns, o `atualizar` e o `remover` usam só o hash de cada versão, para saber se a cópia é antiga.

Medido em 24/12/2026, com o código do ensaio:

| | Hoje | Depois |
|---|---|---|
| Pacote | 5.896.514 bytes | 1.403.505 bytes |
| Arquivos no pacote | 1.139 | 503 |
| Textos antigos | 795 | 159 |

O que sobra cresce pouco: os 159 textos eram 71 KB na v1.4.1, 196 KB na v1.6.0, 327 KB na v1.7.0 e são 395 KB hoje.

**Quem já instalou não sente.** Oito projetos, um por versão (1.0.0, 1.2.0, 1.3.0, 1.4.1, 1.5.1, 1.6.0, 1.6.2 e 1.7.0), com uma pasta própria na lista do `pre-commit`, uma peça e um agente editados, passaram pelos dois pacotes. O diagnóstico do `atualizar`, a simulação do `remover` e os arquivos depois do `--aplicar` saíram iguais nos oito.

## Alternativas medidas e deixadas

- **Texto só das versões publicadas.** O histórico ficaria com 1,82 MB, ainda com texto que ninguém lê, e quem instalou de um clone entre duas versões perderia a comparação.
- **Só as diferenças entre versões.** O histórico inteiro caberia em 0,13 MB, sem perda, mas com um formato novo e um leitor novo para guardar o que ninguém lê. É a saída se os 159 textos um dia pesarem.
- **Comprimir com xz.** 0,46 MB, mas depende de um módulo que nem toda instalação de Python tem.

## Fora de escopo

- **O `atualizar` que não troca nem avisa o agente mudado no kit.** Tem linha própria no índice. O desenho dele (`161226-guarda-de-comandos`, "Os outros itens do relatório") usa o hash do que foi instalado, e não o texto antigo: este plano não o atrapalha.
- **O lançamento da 1.8.0.** Vem depois deste plano, com o roteiro de lançamento.

## Decisões

- **D1. Vai o texto antigo só de quem tem leitor.** A regra mora numa função do gerador, `com_texto`: as instâncias do manifesto e o `pre-commit`, pela mesma constante que a migração usa (`HOOK_ORIGEM`). Leitor novo entra ali, e o `texto_do_blob` diz isso a quem o abrir.
- **D2. O hash de toda versão continua indo, de todos os commits.** É ele que reconhece a cópia antiga, inclusive a de quem instalou de um clone fora de versão.
- **D3. A trava de genérico confere tudo o que sai:** a versão atual de toda peça e cada texto antigo que vai. Texto que não vai não tem o que vazar, e deixa de parar o empacotamento.
- **D4. O limite do teste desce de 6 MiB para 2 MiB.** Com folga de 0,69 MB, ele volta a avisar quando algo estranho entra.

## Histórias

### US-2900 — O pacote só com o que se usa

Como quem instala o prumo, quero baixar só o que o prumo usa, para a instalação ser leve e o pacote poder crescer sem susto.

#### AC-2900 — O texto antigo que ninguém lê fica fora do pacote

- **Dado** o kit com o git completo
- **Quando** o pacote é montado
- **Então** ele leva o texto antigo só das instâncias e do `pre-commit`
- **E** o hash de toda versão de toda peça continua nele
- **E** ele fica abaixo de 2 MiB

Verificação:
1. `python3 tests/gerar-historico.test.py | grep -qF 'ok     objetos: um arquivo por versao da instancia e do pre-commit, com o conteudo do git cat-file, e mais nenhum'`
2. `[ "$(python3 tests/gerar-historico.test.py | grep -cE '^ok .*historico igual ao git log --follow$')" -eq 6 ]`
3. `grep -qF 'limite=$((2 * 1024 * 1024))' tests/empacotamento.test.sh && sh tests/empacotamento.test.sh | grep -qF 'ok     tarball abaixo de 2 MB'`

#### AC-2901 — Quem já instalou não perde nada

- **Dado** um projeto com cópias de versões antigas, e uma lista própria no `pre-commit`
- **Quando** o `atualizar` e o `remover` rodam do pacote, sem o git do kit
- **Então** a cópia antiga continua reconhecida pelo `remover`, e a lista do projeto migra com a mesma resposta que dá no clone
- **E** o projeto da versão anterior fica em dia pelo pacote novo

Verificação:
1. `sh tests/empacotamento.test.sh | grep -qF 'ok     o pacote leva o texto das instâncias e do pre-commit: o remover reconhece a cópia antiga, e a migração, a base'`
2. `sh testar.sh tests/atualizacao-pacote.test.sh`

#### AC-2902 — A trava de genérico confere tudo o que sai

- **Dado** uma versão com dado que não pode ir a público
- **Quando** o pacote é montado
- **Então** a versão atual de qualquer peça com achado para a montagem
- **E** o texto antigo que iria ao pacote, com achado, também para, até o hash dele entrar no `historico-retido`

Verificação:
1. `python3 tests/gerar-historico.test.py | grep -qF 'ok     versao atual com e-mail real sai 1 e diz que e a atual'`
2. `python3 tests/gerar-historico.test.py | grep -qF 'ok     versao antiga com e-mail real sai 1 e lista o hash a reter'`

## Suposições

- Nenhum projeto lê o `historico/` por fora do kit: ele não é peça, não é copiado e não está documentado como interface.
- Os tamanhos são os do `npm pack` desta máquina. O do npm pode variar em poucos bytes.

## Perguntas em aberto

- Nenhuma.

## Grafo de execução

```plano
limite: 1
devs: 1
justificativa: uma tarefa só; a regra, os testes que a cobram e os textos saem no mesmo commit, senão o portão fica vermelho no meio

### T-2900 — O pacote leva só o texto antigo que alguém lê [concluida]
- refs: AC-2900, AC-2901, AC-2902
- depende: -
- escreve: CHANGELOG.md, docs/DOCUMENTACAO.md, docs/LEIA-ME.md, instalador/borda/fonte.py, manutencao/gerar-historico.py, manutencao/historico-retido, tests/empacotamento.test.sh, tests/gerar-historico.test.py
- possui: -
- le: -
- contexto: as D1 a D4. O código está no commit do ramo `ensaio/241226`: trazer esse commit. O que ele tem: em gerar-historico.py, `com_texto` diz as origens com leitor e o laço que junta os textos só passa por elas; em empacotamento.test.sh, o esperado sai do manifesto e não do gerador, a versão plantada com e-mail é de uma instância (numa peça comum a prova passaria à toa), e o pacote responde igual ao clone para cada versão antiga do pre-commit
- prova: ANTES, o pacote tem 795 textos antigos e 5,90 MB; DEPOIS, 159 e 1,40 MB; reprovam pelo motivo certo o gerador que esquece o pre-commit (faltam 6 textos e a migração não acha a base) e o que volta a levar tudo (636 textos a mais e o limite estourado)
- verifica: grep -qF 'for h in hashes if origem in lidas else ():' manutencao/gerar-historico.py && sh testar.sh tests/gerar-historico.test.py tests/empacotamento.test.sh tests/atualizacao-pacote.test.sh tests/remocao.test.py tests/fonte.test.py tests/verificar-generico.test.sh
- executor: mecanico
- decidir: -
```

## Rollback

Reverter o commit da T-2900. O pacote volta a levar todos os textos, e nada no projeto instalado muda.

## Comunicados

## Execução

- Ensaio, em 24/12/2026, antes da aprovação: as verificações dos três critérios passam no ramo `ensaio/241226`. No código de hoje falham as quatro da regra nova, e passam as três que cobram o que não pode mudar.
- T-2900 no desenv, commit `534de2a`: o `verifica` passa e o portão fecha em `testar: 161 harnesses verdes`. O `tests/empacotamento.test.sh` mediu o pacote em 1403536 bytes.
- Conferido: a montagem do pacote no macOS e no Python 3.8, com o CI verde nas três máquinas (rodada 51608483870, no b8b8ad2).
- As duas rodadas de antes, na máquina de Intel do macOS (51591370584 e 51597010514), saíram vermelhas só por tempo, em testes que não são do pacote; o macOS voltou ao arm64 no 1142a37.

## Conferência
