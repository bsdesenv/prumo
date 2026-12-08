> id 051226-2-frentes-sem-brecha.1 · plano [051226-2-frentes-sem-brecha.md](../../051226-2-frentes-sem-brecha.md) · tarefas T-915, T-917, T-909, T-912, T-913, T-916, T-919, T-914, T-918 · gerado por `pecas/scripts/frentes.sh prompts 051226-2-frentes-sem-brecha`: não edite

# Prompt da frente 051226-2-frentes-sem-brecha.1

Você executa só a frente 1 de 2 do plano `docs/plans/051226-2-frentes-sem-brecha.md`. O plano é a fonte; isto é o recorte dele.

## Objetivo
Fechar a brecha por onde uma frente escreve no que é de outra, com os mecanismos: o miolo do `frentes.sh` (`pecas/scripts/frentes/`: `indice`, `trailer`, `comunicar`, `ci`, `faixa` e o `pode-sair`), a regra estreita da `trava-escrita`, o miolo da `trava-frente`, o lado do plugin do OpenCode e os testes de cenário e de instalação. Em 06/12/2026 a T-909, T-912, T-913, T-915, T-916, T-917 e T-919 estão `[concluida]` em `desenv`; abertas, a T-914 (o `pode-sair`) e a T-918 (o cenário e a instalação, que depende da T-914). O status que vale é o do plano em `origin/desenv`.

## O que a fundação entregou
O que a frente 0 deixou pronto, para você usar sem reler o código:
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

## Cuidado
O que não está no código e pesa em cada tarefa que resta:
- T-914: escreva só `pecas/scripts/frentes/pode-sair.sh` e acrescente os casos em `pecas/scripts/frentes/frentes.test.sh`, que já existe com os casos do `comunicar`, do `dono` e do `ci`: não o recrie. O `pode-sair` chama o `ci`, a `faixa` e o `prompts --conferir --so-prompts` como subcomandos da casca, sem refazer a regra; a `faixa` já diz uma linha por arquivo, e a prova pede que o `pode-sair` a repita com o prefixo `faixa:`.
- T-918, a `trava-frente` de verdade: o cenário a roda por `python3 <instalado>/hooks/trava-frente.py` com o JSON do evento no stdin (`tool_name`, `tool_input.file_path` e `cwd`; a raiz é `CLAUDE_PROJECT_DIR` ou o `cwd`, `regra.py:77`), e confere saída 0 ou 2. O Bash por si não acha arquivo: o arquivo que um dos onze jeitos escreve é barrado pelo commit (`frente-commit` → `indice`) e pela `faixa`, não pela trava; a trava, no Bash de subagente, barra o contorno (`--no-verify`, `-c core.hooksPath=`, `commit-tree`, `update-ref`).
- T-918, o que mudou no HEAD desde a etapa 7 (858f872 e 5cee6a6): o módulo comum `pecas/claude/hooks/prumo_frente/descascar.py` descasca os envoltórios (`ENVOLTORIOS`: `env`, `timeout`, `nice`, `nohup`, `command`, `exec`, `stdbuf` e outros) e é importado pela `trava-escrita` (`pecas/claude/hooks/trava-escrita.py:33-39`) e pela `trava-frente` (`regra.py:36-45`); sem ele as duas saem 2 no import. Copie a pasta `prumo_frente/` inteira para o projeto de teste, e a lista de instâncias de `tests/instalacao.test.sh:92-98` precisa trazer `.claude/hooks/prumo_frente/descascar.py` junto de `regra.py` e `__init__.py`. A `trava-escrita` passou a pegar `open(file=..., mode='w')` e `node --eval=`/`--print=`; a `trava-frente` passou a barrar `git commit --no-veri` e `-c alias.*="commit --no-verify"`, e `env`, `timeout` e `nice` na frente do comando contam como o comando de dentro. O `atualizar.py` e o `instalador/borda/diagnostico.py` só apagam a aposentada dentro do projeto (`dentro_do_projeto`): instale sempre num diretório temporário.
- A entrada manual de comunicado, para quando o `comunicar` recusar ou o seu branch for anterior à T-912 (o `comunicar` e o `comunicados` existem desde a T-912, e a `trava-frente` desde a T-916): `- **C-<ddmmaa>-<hhmm>-<frente> → <frente ou todas>:** @<sha> <texto>`, sob a `### Frente 1` de `## Comunicados` do arquivo vivo, e só nela. O `<ddmmaa>-<hhmm>` é `date +%d%m%y-%H%M` (o modelo não sabe a hora), a `<frente>` é a sua completa, `051226-2-frentes-sem-brecha.1`, e o destino é uma frente aberta completa ou `todas`; a mesma frente no mesmo minuto ganha o sufixo `b`. O `@<sha>` é `git rev-parse --short "$(git merge-base HEAD origin/desenv)"`, depois de `git fetch origin desenv` (D5): a base, e nunca o HEAD, que some no rebase. O validador reprova a entrada sem o `@<sha>`, o id repetido e o destino que não é frente aberta.
- O portão deste kit é `sh testar.sh` (roda todo `*.test.py`, `*.test.sh` e `*.test.mjs` versionado ou novo, e sai 1 se algum falhar); além do `verifica` da tarefa, ele tem de estar verde antes do push de cada etapa.
- A recusa no commit só existe depois da T-912 (o `dono` que o `indice` lê) e da T-919 (o índice contra a frente da sessão e a faixa), e o rodapé `Plano:` e `Frente:` do hook do commit-msg só depois da T-909. As três já estão em `desenv`; um branch que não rebaseou na `origin/desenv` desde então não tem a recusa nem o rodapé, e o commit dele passa sem eles. Rebaseie antes da primeira edição: a T-909 não reescreve commit antigo, então o `git log --grep '^Frente: <id>$'` do README é incompleto para o que veio antes dela.

## Antes da primeira edição
1. Rode sempre `sh pecas/scripts/frentes.sh assumir 051226-2-frentes-sem-brecha.1` (pode repetir: ele confere o dono em origin). Recusado, pare e diga ao dev o motivo.
2. Trabalhe no branch `frente/051226-2-frentes-sem-brecha.1`.
3. Do plano, leia só `## Contratos`, os blocos das suas tarefas com o `contexto` de cada uma, os `#### AC-` listados nos `refs` delas e as decisões `D` que o `contexto` citar. Nunca o plano inteiro.
4. Depois do `git fetch`, a próxima é a primeira de "Suas tarefas" que não está `[concluida]` e cujas dependências estão concluídas na `origin/desenv` ou no seu branch.

## Suas tarefas, na ordem
### T-915 · etapa 2 · A trava-escrita vê o interpretador com código na linha, a saída dele e o bash -c
- critérios: AC-909, AC-912, AC-915, AC-932
- depende de: T-900 (fundação)
- escreve: pecas/claude/hooks/trava-escrita.py, pecas/claude/hooks/trava-escrita.test.py

### T-917 · etapa 5 · O plugin do OpenCode chama a trava-frente
- critérios: AC-906
- depende de: T-902 (fundação)
- escreve: pecas/opencode/plugins/safety-net.js, pecas/opencode/plugins/safety-net.test.mjs

### T-909 · etapa 6 · O miolo do rodapé: o frentes.sh trailer grava Plano e Frente no commit
- critérios: AC-912, AC-950
- depende de: T-903 (fundação), T-904 (fundação), T-907 (fundação)
- escreve: pecas/scripts/frentes/trailer.sh, pecas/scripts/frentes/trailer.test.sh

### T-912 · etapa 6 · O frentes.sh comunica, lê os comunicados e acha o dono
- critérios: AC-905, AC-912, AC-919, AC-921, AC-928, AC-944, AC-952
- depende de: T-904 (fundação), T-910 (fundação)
- escreve: pecas/scripts/frentes/dono.sh, pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh

### T-913 · etapa 7 · O frentes.sh diz o resultado do CI do último commit da frente
- critérios: AC-908, AC-929, AC-942, AC-951
- depende de: T-912 (sua)
- escreve: pecas/scripts/frentes/ci.sh, pecas/scripts/frentes/frentes.test.sh

### T-916 · etapa 7 · A trava-frente barra a escrita em arquivo de outra frente e a gravação da frente por subagente
- critérios: AC-904, AC-906, AC-912, AC-916, AC-922, AC-924, AC-930, AC-931
- depende de: T-912 (sua)
- escreve: pecas/claude/hooks/prumo_frente/regra.py, pecas/claude/hooks/prumo_frente/trava-frente.test.py

### T-919 · etapa 7 · O frentes.sh confere o índice do commit e a faixa não enviada contra a frente da sessão
- critérios: AC-904, AC-912, AC-918, AC-924, AC-926
- depende de: T-912 (sua)
- escreve: pecas/scripts/frentes/indice.sh, pecas/scripts/frentes/faixa.sh, pecas/scripts/frentes/indice.test.sh

### T-914 · etapa 8 · O frentes.sh diz se a versão pode sair
- critérios: AC-910, AC-924, AC-936, AC-942, AC-949, AC-951
- depende de: T-913 (sua), T-919 (sua), T-926 (fundação)
- escreve: pecas/scripts/frentes/pode-sair.sh, pecas/scripts/frentes/frentes.test.sh

### T-918 · etapa 9 · O teste de cenário e a instalação: dois worktrees, dois planos abertos e o miolo no projeto
- critérios: AC-912, AC-913, AC-917, AC-918, AC-925, AC-950
- depende de: T-903 (fundação), T-909 (sua), T-911 (fundação), T-914 (sua), T-916 (sua), T-919 (sua)
- escreve: tests/frentes-cenario.test.sh, tests/instalacao.test.sh

## Regras
- Escreva só no que suas tarefas listam em `escreve`, nos compartilhados (-) na sua própria entrada, e, no plano, no status das suas tarefas e na sua subseção `### Frente 1`. O commit recusa arquivo de outra frente.
- Um commit por tarefa, com o `T-NNN` na mensagem, só com a `prova` e o `verifica` dela verdes. O rodapé `Plano:` e `Frente:` o hook do commit-msg grava: não o digite.
- Achou algo que toca arquivo, contrato ou regra de outra frente, bloqueie ou não: comunicar, com `sh pecas/scripts/frentes.sh comunicar <frente|todas> "<achado com arquivo:linha, ou comando e saída>"` (o comando grava o `@<commit-base>` antes do texto, e o `arquivo:linha` vale nesse commit). Se o subcomando sair com o uso (ainda não existe), grave à mão no formato que o `Cuidado` traz, com o `@` da base, `git rev-parse --short "$(git merge-base HEAD origin/desenv)"` depois de `git fetch origin desenv`. Não conserte o arquivo dela.
- No começo de cada etapa: `git fetch`, rebase na `origin/desenv` e `sh pecas/scripts/frentes.sh comunicados`. Se o subcomando sair com o uso (ainda não existe), leia só a seção `## Comunicados` do plano, como está em `origin/desenv`.
- No fim de cada etapa e logo depois de cada comunicado: `git fetch`, rebase na `origin/desenv`, portão do projeto verde e `git push origin HEAD:desenv`, nunca `--force`. Conflito em arquivo que não é seu: pare e pergunte.
- Dependência da fundação que ainda não está em `origin/desenv`: não faça a tarefa, siga nas que não dependem dela e diga ao dev o que espera.
- Merge na `main`, tag, publicação e mudança no que `## Contratos`, um `AC-` ou uma decisão `D` fixam são do dono: pare e pergunte.
- Dúvida que o plano não responde: pergunte ao dev, não escolha por conta própria.

## Pronto quando
Suas tarefas estão `[concluida]`, `sh pecas/scripts/verificar-plano.sh docs/plans/051226-2-frentes-sem-brecha.md` sai 0, o portão do projeto está verde, o trabalho está em `origin/desenv` e a sua subseção de `## Execução` diz o que foi feito e o que ficou.
