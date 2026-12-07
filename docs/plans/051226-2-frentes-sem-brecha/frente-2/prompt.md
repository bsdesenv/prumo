> id 051226-2-frentes-sem-brecha.2 · plano [051226-2-frentes-sem-brecha.md](../../051226-2-frentes-sem-brecha.md) · tarefas T-920, T-921, T-922, T-923, T-924, T-928, T-929 · gerado por `pecas/scripts/frentes.sh prompts 051226-2-frentes-sem-brecha`: não edite

# Prompt da frente 051226-2-frentes-sem-brecha.2

Você executa só a frente 2 de 2 do plano `docs/plans/051226-2-frentes-sem-brecha.md`. O plano é a fonte; isto é o recorte dele.

## Objetivo
A condução e o texto: a `etapa` (fonte e geradas), a skill `spec`, o `roteamento.md`, o `convencoes.md`, a `DOCUMENTACAO.md`, o `README.md`, o `ATUALIZAR.md` e o `CHANGELOG.md`. Em 06/12/2026 a T-920 a T-924 estão `[concluida]` em `desenv`; abertas, a T-928 (a regra do erro de montagem na skill, no roteamento e nas quatro peças dos executores) e a T-929 (o catálogo das oito classes e o teste que prende a regra, que depende da T-928). O status que vale é o do plano em `origin/desenv`.

## O que a fundação entregou
O que a frente 0 e a frente 1 deixaram pronto, para você usar sem reler o código:
- O `comunicar`: `sh pecas/scripts/frentes.sh comunicar <frente|todas> "<texto>"` grava a entrada sob a `### Frente <n>` de `## Comunicados`, com o id `C-<ddmmaa>-<hhmm>-<frente>` e o `@<sha curto da base>` antes do texto; `--mesmo <id>` e `--fechado <id>` fecham o caso; `comunicados` mostra os casos novos endereçados a esta frente (`pecas/scripts/frentes/comunicados.sh:1-24`). É por ele que a `MONTAGEM:` da T-928 se registra.
- O formato conferido: `sh pecas/scripts/verificar-plano.sh <plano>` reprova a entrada fora do formato, sem `@<sha>`, com id repetido, com destino que não é frente aberta e o `mesmo caso` ou `fechado` que cita id inexistente (`verificar-plano.sh:73-110` e `comunicados_conjunto`, `:993-1021`).
- A conferência conjunta (T-910): com dois ou mais planos abertos, `verificar-plano.sh <plano>` confere id repetido, arquivo em dois donos e `depois:` (`conjunto`, `verificar-plano.sh:796-799`); o plano reprovado fica fora do `--donos`. Os casos que o catálogo da T-929 cita existem em `pecas/scripts/verificar.test.sh`: `proposto-conflito-reprova` (`:297-306`), `depois-no-cabecalho-nao-conta` (`:403-409`) e `depois-ciclo-reprova` (`:455-461`), com o modelo em `pecas/scripts/fixtures/abertos/modelo.md`.
- A skill já traz a condução por etapa e por frente: `pecas/spec/SKILL.md:146-161` ("Conduzir a fase": o condutor, o CI, a faixa, o `ci --fechar` e o `pode-sair`); a `etapa` devolve `OUTRA FRENTE:` e lê o `comunicados` (`manutencao/agentes/etapa.md:39-42` e `:54`).
- As peças dos executores saem da fonte: `manutencao/agentes/<nome>.md` e `manutencao/agentes/frontmatter/<runtime>/<nome>.yml`, por `python3 manutencao/gerar-agentes.py` (`--verificar` sai 1 com cópia defasada ou sobrando); `pecas/claude/agents/` e `pecas/opencode/agents/` não se editam, e o `levantamento` só existe no Claude.
- O dono do arquivo e o CI: `sh pecas/scripts/frentes.sh dono <arquivo>` (plano, tarefa e frente) e `sh pecas/scripts/frentes.sh ci` (uma linha `ci:`, `frentes/ci.sh:1-45`); a trava de arquivo no commit é `pecas/hooks/frente-commit` e a do rodapé, `pecas/hooks/frente-trailer`.

## Cuidado
O que não está no código e pesa em cada tarefa que resta:
- T-928 e T-929 escrevem arquivos que a frente 1 não toca, mas o `comunicar` e a `trava-frente` valem para você: arquivo de outra frente você não edita, e o achado sobre ele vai ao comunicado. A `pecas/spec/SKILL.md:156` é da Emenda 5 e está com o dono: não a edite, nem as linhas de "Conduzir a fase"; a seção "Erro de montagem" entra como `###` depois dela e antes de "O passo de revisão". A peça `condutor` fica como está. Os textos de `pecas/` e do catálogo não levam caminho local nem nome de pessoa (`sh tests/portabilidade.test.sh`).
- A entrada manual de comunicado, para quando o `comunicar` recusar ou o seu branch for anterior à T-912 (o `comunicar` e o `comunicados` existem desde a T-912, e a `trava-frente` desde a T-916): `- **C-<ddmmaa>-<hhmm>-<frente> → <frente ou todas>:** @<sha> <texto>`, sob a `### Frente 2` de `## Comunicados` do arquivo vivo, e só nela. O `<ddmmaa>-<hhmm>` é `date +%d%m%y-%H%M` (o modelo não sabe a hora), a `<frente>` é a sua completa, `051226-2-frentes-sem-brecha.2`, e o destino é uma frente aberta completa ou `todas`; a mesma frente no mesmo minuto ganha o sufixo `b`. O `@<sha>` é `git rev-parse --short "$(git merge-base HEAD origin/desenv)"`, depois de `git fetch origin desenv` (D5): a base, e nunca o HEAD, que some no rebase. O validador reprova a entrada sem o `@<sha>`, o id repetido e o destino que não é frente aberta.
- O portão deste kit é `sh testar.sh` (roda todo `*.test.py`, `*.test.sh` e `*.test.mjs` versionado ou novo, e sai 1 se algum falhar); além do `verifica` da tarefa, ele tem de estar verde antes do push de cada etapa. A T-929 só fecha com o validador seguindo em 0 falha e `sh pecas/scripts/verificar.test.sh` verde.
- A recusa no commit só existe depois da T-912 (o `dono` que o `indice` lê) e da T-919 (o índice contra a frente da sessão e a faixa), e o rodapé `Plano:` e `Frente:` do hook do commit-msg só depois da T-909. As três já estão em `desenv`; um branch que não rebaseou na `origin/desenv` desde então não tem a recusa nem o rodapé, e o commit dele passa sem eles. Rebaseie antes da primeira edição.

## Antes da primeira edição
1. Rode sempre `sh pecas/scripts/frentes.sh assumir 051226-2-frentes-sem-brecha.2` (pode repetir: ele confere o dono em origin). Recusado, pare e diga ao dev o motivo.
2. Trabalhe no branch `frente/051226-2-frentes-sem-brecha.2`.
3. Do plano, leia só `## Contratos`, os blocos das suas tarefas com o `contexto` de cada uma, os `#### AC-` listados nos `refs` delas e as decisões `D` que o `contexto` citar. Nunca o plano inteiro.
4. Depois do `git fetch`, a próxima é a primeira de "Suas tarefas" que não está `[concluida]` e cujas dependências estão concluídas na `origin/desenv` ou no seu branch.

## Suas tarefas, na ordem
### T-920 · etapa 2 · A etapa devolve OUTRA FRENTE, grava pelo comunicar, lê o que chegou e confere o CI
- critérios: AC-907, AC-908, AC-924, AC-929, AC-942, AC-943
- depende de: T-900 (fundação)
- escreve: manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, tests/etapa.test.py

### T-921 · etapa 2 · A skill: o arquivo vivo, o registro da frente, os comunicados endereçados, os ids e o depois
- critérios: AC-914, AC-920, AC-922, AC-940, AC-943, AC-944, AC-953
- depende de: T-900 (fundação)
- escreve: pecas/spec/SKILL.md, tests/skill-spec.test.py

### T-922 · etapa 3 · A skill: o condutor no lugar da etapa, o CI e o pode sair em "Conduzir a fase"
- critérios: AC-908, AC-910, AC-911, AC-914, AC-924, AC-929, AC-942, AC-951
- depende de: T-921 (sua), T-901 (fundação)
- escreve: pecas/spec/SKILL.md, tests/skill-spec.test.py

### T-923 · etapa 3 · O roteamento para N frentes e o convencoes com o título pendente e a linha ci
- critérios: AC-910, AC-914, AC-940, AC-943
- depende de: T-900 (fundação), T-901 (fundação)
- escreve: pecas/spec/templates/roteamento.md, pecas/spec/templates/convencoes.md

### T-924 · etapa 4 · A documentação, o README e o CHANGELOG
- critérios: AC-914, AC-940, AC-943, AC-953
- depende de: T-922 (sua), T-923 (sua)
- escreve: docs/DOCUMENTACAO.md, README.md, CHANGELOG.md, ATUALIZAR.md

### T-928 · etapa 9 · O erro de montagem vira regra: a seção na skill e no roteamento e a linha MONTAGEM: nas peças dos executores
- critérios: AC-955
- depende de: T-906 (fundação), T-920 (sua), T-921 (sua), T-922 (sua), T-923 (sua)
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md, manutencao/agentes/etapa.md, manutencao/agentes/pleno.md, manutencao/agentes/mecanico.md, manutencao/agentes/levantamento.md, pecas/claude/agents/etapa.md, pecas/claude/agents/pleno.md, pecas/claude/agents/mecanico.md, pecas/claude/agents/levantamento.md, pecas/opencode/agents/etapa.md, pecas/opencode/agents/pleno.md, pecas/opencode/agents/mecanico.md

### T-929 · etapa 10 · O catálogo de erros de montagem e o teste que prende a regra, as peças e a conferência
- critérios: AC-955
- depende de: T-928 (sua)
- escreve: pecas/spec/templates/erros-de-montagem.md, tests/montagem.test.py

## Regras
- Escreva só no que suas tarefas listam em `escreve`, nos compartilhados (-) na sua própria entrada, e, no plano, no status das suas tarefas e na sua subseção `### Frente 2`. O commit recusa arquivo de outra frente.
- Um commit por tarefa, com o `T-NNN` na mensagem, só com a `prova` e o `verifica` dela verdes. O rodapé `Plano:` e `Frente:` o hook do commit-msg grava: não o digite.
- Achou algo que toca arquivo, contrato ou regra de outra frente, bloqueie ou não: comunicar, com `sh pecas/scripts/frentes.sh comunicar <frente|todas> "<achado com arquivo:linha, ou comando e saída>"` (o comando grava o `@<commit-base>` antes do texto, e o `arquivo:linha` vale nesse commit). Se o subcomando sair com o uso (ainda não existe), grave à mão no formato que o `Cuidado` traz, com o `@` da base, `git rev-parse --short "$(git merge-base HEAD origin/desenv)"` depois de `git fetch origin desenv`. Não conserte o arquivo dela.
- No começo de cada etapa: `git fetch`, rebase na `origin/desenv` e `sh pecas/scripts/frentes.sh comunicados`. Se o subcomando sair com o uso (ainda não existe), leia só a seção `## Comunicados` do plano, como está em `origin/desenv`.
- No fim de cada etapa e logo depois de cada comunicado: `git fetch`, rebase na `origin/desenv`, portão do projeto verde e `git push origin HEAD:desenv`, nunca `--force`. Conflito em arquivo que não é seu: pare e pergunte.
- Dependência da fundação que ainda não está em `origin/desenv`: não faça a tarefa, siga nas que não dependem dela e diga ao dev o que espera.
- Merge na `main`, tag, publicação e mudança no que `## Contratos`, um `AC-` ou uma decisão `D` fixam são do dono: pare e pergunte.
- Dúvida que o plano não responde: pergunte ao dev, não escolha por conta própria.

## Pronto quando
Suas tarefas estão `[concluida]`, `sh pecas/scripts/verificar-plano.sh docs/plans/051226-2-frentes-sem-brecha.md` sai 0, o portão do projeto está verde, o trabalho está em `origin/desenv` e a sua subseção de `## Execução` diz o que foi feito e o que ficou.
