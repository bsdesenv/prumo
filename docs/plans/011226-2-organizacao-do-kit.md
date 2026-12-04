# Organização do kit: a raiz por papel, sem quebrar quem já instalou

**Data:** 01/12/2026 · status: concluído em 01/12/2026, o layout por papel (`pecas/`, `instalador/`, `manutencao/`, `tests/`) está na v1.0.0 (`git ls-tree v1.0.0`) e o `tests/raiz.test.py` o guarda; a v1.7.0 do registro é a numeração de antes do v1.0.0 (o CHANGELOG.md abre nele)

Antes da primeira publicação no npm, o dono perguntou se a organização do repositório é a que um
engenheiro sênior faria, porque o `files` do `package.json` lista 25 pastas e arquivos. A lista em si
é a prática certa: dizer o que entra no pacote é o que não vaza, e o `.npmignore`, que diz o que fica
fora, é por onde os pacotes vazam. Ela é longa porque o conteúdo está espalhado. Decidido com o dono:
a v1.6.0 sai como está, já provada, e a reorganização vem numa versão só dela.

## 1. O que a análise achou

| Onde | Problema |
|---|---|
| Raiz | Quatro papéis misturados em 35 entradas: o que vai ao projeto, o motor do instalador, as ferramentas de quem mantém e a documentação. No GitHub, essa lista vem antes do README |
| O que vai ao projeto | Espalhado em `claude/`, `opencode/`, `hooks/`, `mcp/`, `memory/`, `spec/`, `ci/`, `agentes/` e metade de `scripts/`; a outra metade (`scripts/kit/`) é do mantenedor |
| `spec/` | Na raiz do kit é o fonte das skills `spec`, `spec-analyze` e `consumo` e dos modelos da spec; no projeto, `spec/` é a documentação do próprio projeto. O mesmo nome com dois sentidos |
| Motor | `instalar.py`, `atualizar.py`, `remover.py`, `problemas.py`, `maquina.json`, `conferir-maquina.sh` e `backup.sh` soltos na raiz, ao lado de `instalador/` |
| Ferramentas do mantenedor | `gerar-historico.py`, `testar.sh` e `verificar-generico.permitidos` na raiz; `avaliacao/` e `scripts/kit/` fora de um lugar comum |
| Teste do safety-net | Interrompido, deixa na raiz as pastas `.safety-net-*`, com um `.env` falso. Elas nascem na raiz de propósito, porque a lista do safety-net é relativa a ela; o que falta é limpar sempre |

Achado na mesma análise e já corrigido na v1.6.0: o `npm pack` de uma pasta de trabalho levava o
`claude/hooks/safety-net.log` local, porque entra tudo o que está nas pastas listadas. O `files` ganhou
`!**/*.log`, e o `empacotamento.test.sh` planta o log e exige que ele fique fora.

Achado na publicação: com `ignore-scripts=true` no npm da máquina, que é a configuração segura, o
`npm pack` local não roda o `prepack` e leva a pasta `historico/` como ela estiver, mesmo velha. Na
máquina do mantenedor, ela ainda tinha 128 versões de antes da migração. O pacote publicado saiu
certo, porque o CI gera o histórico do zero; a publicação é só pelo CI, mas o pacote não deveria
depender disso.

## 2. O que não muda: os contratos

| O quê | Por quê |
|---|---|
| `COMO-REPLICAR.md` na raiz | É por ele que o projeto instalado acha o clone do kit ([aviso-kit.py:42](../../claude/hooks/aviso-kit.py), `spec/consumo/SKILL.md:47`). Movido, o aviso de versão nova some de todo projeto instalado, e é esse aviso que leva o projeto a atualizar |
| `ATUALIZAR.md` na raiz | O texto do aviso que os projetos já têm manda ler o `ATUALIZAR.md` do kit ([aviso-kit.py:114](../../claude/hooks/aviso-kit.py)). O `PROBLEMAS.md` fica ao lado, por ser documento de quem usa |
| `instalar.py`, `atualizar.py`, `remover.py`, `problemas.py` na raiz | A porta do clone (`python3 prumo/instalar.py`) está no README, no site e nos roteiros. Ficam como entradas finas, que chamam o motor |
| Os destinos no projeto | Nada muda no projeto: `.claude/`, `spec/`, os hooks e os scripts caem onde caem hoje |
| Os comandos do `npx` | `instalar`, `atualizar`, `remover` e `problemas`, com as mesmas opções |

## 3. A estrutura proposta

```
prumo/
├─ README.md  LICENSE  CHANGELOG.md  package.json
├─ COMO-REPLICAR.md  ATUALIZAR.md  PROBLEMAS.md     contrato: ficam
├─ instalar.py  atualizar.py  remover.py  problemas.py   contrato: entradas finas
├─ bin/          o shim do npx
├─ motor/        instalador/, maquina.json, conferir-maquina.sh, backup.sh
├─ pecas/        tudo o que vai ao projeto
│  ├─ claude/  opencode/  hooks/  mcp/  memory/  ci/  scripts/
│  ├─ agentes/   o fonte dos agentes gerados
│  └─ skills/    spec/, spec-analyze/, consumo/ e os modelos (hoje em spec/)
├─ docs/         DOCUMENTACAO.md, LEIA-ME.md, site/, plans/
├─ tests/
└─ manutencao/   gerar-historico.py, verificar-*, historico-legado/, historico-retido, avaliacao/
```

O `files` cai para as entradas da raiz que são contrato, `bin/`, `motor/`, `pecas/`, `historico/` e a
`DOCUMENTACAO.md`. Fica no executar: os nomes (`motor/`, `pecas/` e `manutencao/` seguem a língua do
kit) e se a `skills/ambiente-ia/`, que só o kit lê, vai para `motor/` ou fica.

## 4. Como mover sem quebrar a atualização

A atualização reconhece a cópia do projeto pelo histórico da origem dela no kit. Mudar a origem é o
risco do plano.

- O `git log --follow` do `atualizar.py` e do `gerar-historico.py` já atravessa a renomeação. Por isso
  cada peça se move com `git mv`, num commit só de movimentos, sem mudar conteúdo: com conteúdo junto,
  o git pode não reconhecer a renomeação e cortar o histórico.
- O `historico-legado/pecas.json` é indexado pela origem antiga. Ganha as chaves novas no mesmo
  commit, e o `gerar-historico.test.py` prova que a versão legada de uma peça movida continua
  reconhecida.
- Tudo o que cita caminho do kit muda junto: o `maquina.json` (peças, instâncias e pastas), o
  `package.json`, o shim, os workflows, o `testar.sh`, o `verificar-generico.permitidos`, os testes, a
  árvore e as referências da `DOCUMENTACAO.md` e os roteiros.

## 5. A prova

1. O `testar.sh` verde nas duas rodadas do CI.
2. Um projeto instalado pela v1.6.0 do npm atualiza pela v1.7.0 empacotada: diagnóstico sem nenhuma
   cópia intacta tida como editada, e o `atualizar --aplicar` sem sobra.
3. Os quatro projetos que usam o kit, em cópias da camada de IA: o diagnóstico do `atualizar` pela
   v1.6.0 e pela v1.7.0 sai igual, arquivo por arquivo, como na [abertura pública](011226-abertura-publica.md#4-a-migração-executada).
4. A lista do tarball da v1.7.0 contra a da v1.6.0: os mesmos arquivos, só em outros caminhos, mais
   nada.
5. Um clone antigo do kit ao lado de um projeto: o aviso de versão nova continua achando o kit pelo
   `COMO-REPLICAR.md`.

## 6. Tarefas

| # | Tarefa | Depende de | Prova |
|---|---|---|---|
| T1 | ~~O teste do safety-net não deixa fixture na raiz~~ Feito: interrompido por sinal, sai pelo trap de saída (no dash, só com a armadilha do sinal); morto com `kill -9`, a rodada seguinte apaga a sobra com mais de uma hora; e o `.gitignore` do kit cobre as sobras e o log da trava | — | `safety-net-sobras.test.sh`, com mutação |
| T2 | ~~Os movimentos, só com `git mv`~~ Feito: 250 renomeações num commit só de movimentos, com os hooks do git e as exceções da trava já no caminho novo | — | `git log --follow` das peças chega à v1.5.1 |
| T3 | ~~Os caminhos citados~~ Feito: o `maquina.json`, o `package.json` (as peças viram uma entrada, `pecas/`), o motor, os scripts que acham a raiz pela própria posição, os workflows e os testes | T2 | `testar.sh` verde, 50 harnesses |
| T4 | ~~As chaves novas do `historico-legado`~~ Feito: as 45 origens legadas no caminho novo | T2 | as 118 origens do histórico gerado com o mesmo conjunto de versões de antes, peça por peça |
| T5 | ~~A documentação~~ Feito: a árvore do kit em `pecas/` e `manutencao/`, as referências, os roteiros e o guia de quem mantém | T3 | `verificar-links` sem link quebrado, e todo caminho `pecas/` ou `manutencao/` citado existe |
| T6 | ~~As provas 2 a 5 da seção 5~~ Feito, na seção 8 | T3, T4 | os diagnósticos iguais |
| T7 | ~~O `historico/` velho de uma máquina não chega ao registro~~ Feito: o `package.json` exige proveniência, e o `npm publish` fora do CI para com `EUSAGE` antes de enviar nada. O pacote não roda código no `npm pack` com `ignore-scripts`, então a trava fica na publicação | — | `publicacao.test.sh`, com mutação; provado no npm 10 e no 11 contra um registro falso |

## 8. A execução

A raiz passou de 18 arquivos e 17 pastas para 17 arquivos e 9 pastas, e o `files` do pacote, de 27
entradas para 19. Os desvios da proposta, decididos na execução:

- O `backup.sh` fica na raiz: é decisão do dono, registrada no contrato da raiz (`tests/raiz.test.py`).
- O `spec/` foi inteiro para `pecas/spec/`, sem se dividir em skills e modelos: dentro de `pecas/` o
  nome já não se confunde com o `spec/` do projeto, e a divisão mudaria muito mais caminho.
- Não há `motor/`: o `instalador/` já é o motor, e o `maquina.json` e o `conferir-maquina.sh` ficam na
  raiz, porque os roteiros e o shim os chamam pelo nome. As quatro entradas `.py` ficam como estão.
- Ficam também o `skills/ambiente-ia/`, que o README aponta ao agente, e o
  `verificar-generico.permitidos`, que a trava lê pelo caminho na história de cada commit.

O que uma troca de texto às cegas quebraria, e a execução pegou: o `.claude/` do projeto; a variável
de shell `$hooks/`; o `hooks/` relativo ao `.claude/` do projeto, na árvore da documentação e numa
conferência do `ATUALIZAR.md`; os caminhos do kit depois de `$K/`, `$KIT/`, `$PKG/` e `$AVALIACAO_KIT/`;
os destinos dos links (`../spec/...`); e os scripts que acham a raiz subindo pastas.

Para quem mantém: o link local `.claude/hooks` do kit, que dá os hooks às sessões no próprio kit, aponta
para `pecas/claude/hooks`. No kit, o harness do safety-net cria as fixtures dentro de `pecas/`, e o
`.gitignore` as cobre em qualquer pasta. A skill de consumo diz que, numa janela que começa antes da
mudança, o `git log` passa também os caminhos antigos.

As provas da seção 5:

1. O `testar.sh` verde, com 50 harnesses.
2. Um projeto instalado pela v1.6.0 do npm, atualizado pelo pacote novo: o diagnóstico acusa só as
   peças que ganharam versão nova, o `--aplicar` sai 0, e depois tudo fica em dia, sem sobra.
3. Os quatro projetos que usam o kit, em cópias da camada de IA: o diagnóstico sai igual ao de antes,
   menos as cópias em dia das peças com versão nova, que passam a defasadas. Nenhuma vira editada.
4. O tarball contra o de antes: os mesmos arquivos, só em outros caminhos; o histórico ganha os 7
   objetos das versões novas e não perde nenhum.
5. O `COMO-REPLICAR.md` segue na raiz: o aviso de versão nova acha o kit como antes.

## 9. Registro

| Data | O que | Commit |
|---|---|---|
| 01/12/2026 | Análise e plano; o `.log` fora do pacote já na v1.6.0 | `02e9714` |
| 01/12/2026 | T7: a publicação só pelo CI | `cf10d6a` |
| 01/12/2026 | T1: o harness do safety-net sem sobras na raiz | `4fffbb6` |
| 01/12/2026 | T2 a T6: os movimentos, os caminhos, o histórico, a documentação e as provas | `6940f18`, `79c5f7c` |
| 01/12/2026 | A v1.7.0 publicada no npm, com proveniência, depois do portão de versão no push da tag | `c9a45de`, `73857bf`, `v1.7.0` |
