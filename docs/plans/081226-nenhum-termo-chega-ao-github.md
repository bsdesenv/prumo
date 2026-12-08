# Nenhum termo chega ao GitHub: a trava sem lista recusa, os ganchos viram obrigação da IA, a tag e a publicação conferem o histórico com a lista

> **Ordem do dono em 08/12/2026: este plano entra na frente da fila; o 071226-2 passa a vir depois dele.**
>
> 08/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> depois: 071226-cada-sinal-ensina-o-plano (formal no campo `depois:` do bloco `plano`; este plano vem depois do 071226, que está fechado) ·
> Nasce do incidente de 06-07/12/2026: um termo entrou num arquivo de teste e chegou ao GitHub. Este arquivo é público: não traz termo, hash de blob, hash de commit nem nome de máquina ligados ao incidente.

## Contexto

Um termo entrou num arquivo de teste e chegou ao GitHub. Saiu do arquivo no dia seguinte, mas a versão antiga ficou na história. A versão 1.5.0, montada no CI sem a lista, levou essa versão no histórico do pacote. Qualquer um dos buracos abaixo basta para o incidente se repetir. Estado de hoje, em `origin/desenv`:

1. Sem lista configurada, ou com caminho que não existe, a trava só avisa e sai 0: `manutencao/verificar-generico.sh:103-112`, `:317`, `:328`. O gerador do pacote repassa o aviso: `manutencao/gerar-historico.py:108-110`, `:117-118`.
2. Os ganchos versionados chamam a trava: `.githooks/pre-commit:9`, `.githooks/commit-msg:9`, `.githooks/pre-push:10,15`. Em tag, o pre-push só roda `verificar-versao.sh`: `.githooks/pre-push:19-22`. Os ganchos só ficam ligados onde rodou `manutencao/ligar-no-kit.py:159-172`, e só se `core.hooksPath` estiver vazio. Clone novo nasce sem eles.
3. O safety-net deixa passar commit e push (`pecas/claude/hooks/safety-net.sh:775-777`) e não olha `--no-verify`. O teste `pecas/opencode/plugins/safety-net.test.mjs:277-281` afirma que `git commit --no-verify` passa. Nenhuma peça da IA lê a lista.
4. O CI roda sem a lista, só a camada de padrões: `.github/workflows/testar.yml:52-66`. O `publicar.yml` não usa segredo (`:2`) e chega à trava só pelo prepack do `npm stage publish` (`:44-46`).
5. Os testes isolam a configuração e montam a própria lista: `tests/verificar-generico.test.sh:14`, `tests/gerar-historico.test.py:77-78`.

## Fora de escopo

- A mesma guarda para os projetos que instalam o prumo (padrões de segredo e lista própria do projeto): D8, plano próprio se o dono quiser.
- Gravar o segredo, ligar a varredura do GitHub e configurar a lista em cada ambiente: passos do dono, na seção própria abaixo. Nenhuma tarefa deste plano faz isso.
- Reescrever a história do kit: só o procedimento escrito em D6, que é executado se o incidente se repetir.

## Decisões

**D1. Sem lista, recusa.** Na cópia do kit, a trava sem a lista configurada, com caminho que não existe ou com arquivo ilegível sai com erro no commit, no envio e no gerador do pacote, e diz como configurar a lista. Existe um único modo sem lista, que confere só os padrões: ele é explícito, por variável de ambiente, e serve ao CI de pull request vindo de fork. O log desse modo diz que a lista não foi usada. Os testes seguem montando a própria lista.

**D2. Ganchos obrigatórios para a IA.** Numa cópia do kit, o safety-net (Claude e OpenCode) recusa `git commit` e `git push` quando `core.hooksPath` não aponta para `.githooks`. Recusa também `--no-verify`, e o `-n` do commit, nessas cópias. A cópia do kit se reconhece por `manutencao/verificar-generico.sh` e `.githooks/pre-push` na raiz do repositório do comando, inclusive com `git -C <dir>` e `cd <dir> &&`. A mensagem diz o comando que liga os ganchos. Fora da cópia do kit nada muda: o caso de `safety-net.test.mjs:277-281` segue passando.

**D3. O portão local exige ganchos e lista.** `sh testar.sh` fora do CI falha, com a instrução, se a cópia não tem `core.hooksPath=.githooks` ou se a lista não está configurada. No CI essa conferência não roda.

**D4. A tag confere o pacote.** Ao enviar tag `v*`, o pre-push roda o gerador do histórico com a lista, chamando o script direto (o npm desta máquina tem `ignore-scripts`), e recusa a tag se a trava acusar.

**D5. A publicação confere com a lista.** O `publicar.yml` e o `testar.yml` (este em push) leem a lista de um segredo do repositório, `PRUMO_TERMOS`. Antes de qualquer uso, mascaram cada linha no log com `::add-mask::` e só então rodam a trava completa. Sem o segredo, o `publicar.yml` falha e não publica. Pull request de fork roda no modo do D1. Gravar o segredo é passo do dono.

**D6. Procedimento de vazamento.** `docs/DOCUMENTACAO.md` ganha a seção "Se um termo chegar ao GitHub", sem hash e sem termo, com estes passos:

1. parar lançamentos;
2. corrigir a ponta;
3. reescrever a história com `git filter-repo` e conferir árvores e contagens antes e depois;
4. desligar o `publicar.yml` durante o push com `--force-with-lease` e religar depois;
5. sincronizar cada cópia: `fetch`, `reset`, `reflog expire`, `gc` e a conferência com `cat-file`;
6. pedir ao suporte do GitHub a purga, com os dados que o suporte pede (repositório, número de PRs afetados, primeiro commit mudado, LFS, tipo do dado);
7. lançar versão nova e despublicar a afetada dentro de 72 h.

**D7. Varredura de segredos do GitHub.** O dono liga, no repositório, a varredura de segredos e o bloqueio de envio com os padrões do GitHub, que são grátis em repositório público. Isso não cobre os termos da lista, mas cobre chaves e tokens. É passo do dono.

**D8. Fora deste plano:** a mesma guarda para os projetos que instalam o prumo (padrões de segredo e lista própria do projeto) vira plano próprio, se o dono quiser.

**Decisões do dono de 08/12/2026, que fecham o que o pleno ou o mecânico não decidem:**

- D1: a variável do modo explícito é `PRUMO_SO_PADROES=1`. Nesse modo, a mensagem em stderr é: `verificar-generico: modo só padrões (PRUMO_SO_PADROES=1); a lista não foi usada`. Sem a lista, com caminho inexistente ou com arquivo ilegível, a trava sai 2 com a mensagem: `verificar-generico: sem a lista de termos; configure com git config --global prumo.termos <arquivo>`. O gerador sem lista sai 1 e repassa essa mensagem.
- D5: o script é `manutencao/preparar-lista-ci.sh`. Lê a variável `PRUMO_TERMOS`. Se estiver vazia, imprime em stderr `preparar-lista-ci: segredo PRUMO_TERMOS ausente; sem a lista não se publica` e sai 1. Grava a lista em `${RUNNER_TEMP:-${TMPDIR:-/tmp}}/prumo-termos` com `umask 077`. Para cada linha não vazia e que não seja comentário, emite `::add-mask::<linha>` com `printf`, antes de qualquer outro uso. Não há `set -x` no script. Depois roda `git config --global prumo.termos <arquivo>` e imprime só `preparar-lista-ci: lista pronta, N linhas`. O `publicar.yml` chama o script antes do `npm stage publish`, com `env: PRUMO_TERMOS: ${{ secrets.PRUMO_TERMOS }}`. O `testar.yml` chama o script em push e em pull request do próprio repositório. Em pull request de fork (`github.event.pull_request.head.repo.fork == true`), usa `PRUMO_SO_PADROES=1` em vez do script.
- Juiz: não há tarefa de juiz. Fica só o painel que o validador deriva dos caminhos de trava.
- `limite` do bloco: 3.
- O `depois:` do 071226-2 passa a citar este plano, no bloco `plano` e na prosa do cabeçalho.

## Passos do dono

Estes passos não são tarefas do executor. Quem executa o plano os lista ao dono e não os faz.

- Gravar o segredo (D5): `gh secret set PRUMO_TERMOS -R bsdesenv/prumo < <arquivo da lista>`.
- Ligar, no repositório, a varredura de segredos e o bloqueio de envio com os padrões do GitHub (D7).
- Em cada ambiente que trabalha no kit: configurar a lista com `git config --global prumo.termos <arquivo>` e rodar `python3 manutencao/ligar-no-kit.py`.

## Critérios de aceite

#### AC-1708 — D1: sem lista, a trava recusa; o modo explícito passa e diz que a lista não foi usada
- Então, sem `prumo.termos` e sem o arquivo padrão, `manutencao/verificar-generico.sh` sai 2 nos modos de árvore, de commit, de envio e de histórico, com a instrução `configure com git config --global prumo.termos <arquivo>`
- E com `PRUMO_SO_PADROES=1` sai 0 e diz `a lista não foi usada`
- E a mutação (a mudança do arquivo desfeita para a versão de HEAD, antes do commit) faz `tests/verificar-generico.test.sh` falhar

Verificação:
1. `t=$(mktemp -d) && GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -q 'configure com git config --global prumo.termos' "$t/err"`
   resultado: código 2 e a instrução no stderr, no modo de árvore.
2. `t=$(mktemp -d) && GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh --commits HEAD > /dev/null 2> "$t/err"; test $? -eq 2`
   resultado: código 2 no modo de commit.
3. `t=$(mktemp -d) && GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh --commits HEAD --not --remotes=origin > /dev/null 2> "$t/err"; test $? -eq 2`
   resultado: código 2 no modo de envio, o mesmo que o pre-push usa.
4. `t=$(mktemp -d) && mkdir "$t/objetos" && echo '{"formato": 1, "pecas": []}' > "$t/pecas.json" && GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh --historico "$t" > /dev/null 2> "$t/err"; test $? -eq 2`
   resultado: código 2 no modo de histórico.
5. `t=$(mktemp -d) && GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" PRUMO_SO_PADROES=1 sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 0 && grep -q 'a lista não foi usada' "$t/err"`
   resultado: código 0 e a mensagem do modo explícito no stderr.
6. `sh tests/verificar-generico.test.sh > /dev/null`
   resultado: código 0. O teste monta a própria lista e cobre os modos sem lista e o explícito.
7. Mutação: `d=$(mktemp -d) && cp manutencao/verificar-generico.sh "$d/" && git checkout -q -- manutencao/verificar-generico.sh && { sh tests/verificar-generico.test.sh > /dev/null 2>&1; r=$?; cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; test $r -ne 0; }`
   resultado: código 0. Com a mudança desfeita, o teste falha, e o arquivo volta ao estado da tarefa.

#### AC-1709 — D1: o gerador do pacote sem lista falha; com lista e um objeto com termo, falha; sem termo, passa
- Então `manutencao/gerar-historico.py` sai 1 e repassa a instrução quando não há lista; com lista e um objeto plantado com termo, sai 1 com o achado; sem termo, sai 0
- E a mutação (a mudança do gerador desfeita) faz `tests/gerar-historico.test.py` falhar

Verificação:
1. `python3 tests/gerar-historico.test.py > /dev/null`
   resultado: código 0. O teste tem os três casos: sem lista, com termo plantado e sem termo.
2. Mutação: `d=$(mktemp -d) && cp manutencao/gerar-historico.py "$d/" && git checkout -q -- manutencao/gerar-historico.py && { python3 tests/gerar-historico.test.py > /dev/null 2>&1; r=$?; cp "$d/gerar-historico.py" manutencao/gerar-historico.py; test $r -ne 0; }`
   resultado: código 0. Com a mudança desfeita, o teste falha.

#### AC-1710 — D4: numa sequência de commits em que o termo entra e sai antes do envio, o push é recusado
- Então o `.githooks/pre-push` recusa o envio quando algum commit que sobe tem termo, mesmo que um commit seguinte o tire, e o remoto bare fica sem a ref
- E o teste prova isso com repositório temporário e remoto bare, com HOME isolado e a lista montada no próprio repositório temporário
- E a mutação (o pre-push desfeito) faz o teste falhar

Verificação:
1. `sh tests/pre-push.test.sh > /dev/null`
   resultado: código 0. O teste cria o repositório temporário e o remoto bare, faz os commits com o termo entrando e saindo, tenta o push e confere a recusa.
2. `grep -q 'bare' tests/pre-push.test.sh`
   resultado: código 0. O teste usa remoto bare.
3. Mutação: `d=$(mktemp -d) && cp .githooks/pre-push "$d/" && git checkout -q -- .githooks/pre-push && { sh tests/pre-push.test.sh > /dev/null 2>&1; r=$?; cp "$d/pre-push" .githooks/pre-push; test $r -ne 0; }`
   resultado: código 0. Com a mudança desfeita, o teste falha.

#### AC-1711 — D4: o push de tag `v*` com uma versão do histórico que tem termo é recusado
- Então o pre-push, ao subir `refs/tags/v*`, roda `python3 manutencao/gerar-historico.py` com a lista e recusa a tag se a trava acusar
- E o teste tem o caso de tag com versão que tem termo (recusada) e o de tag sem termo (aceita)

Verificação:
1. `sh tests/pre-push.test.sh > /dev/null`
   resultado: código 0. O caso de tag `v*` com termo no histórico é recusado; o caso sem termo é aceito.
2. Mutação: `d=$(mktemp -d) && cp .githooks/pre-push "$d/" && git checkout -q -- .githooks/pre-push && { sh tests/pre-push.test.sh > /dev/null 2>&1; r=$?; cp "$d/pre-push" .githooks/pre-push; test $r -ne 0; }`
   resultado: código 0. Com a mudança desfeita, o teste falha.

#### AC-1712 — D2: nos dois safety-nets, commit e push numa cópia do kit sem ganchos são recusados; numa cópia que não é do kit, nada muda
- Então, no safety-net sh e no js, commit e push numa cópia do kit sem `core.hooksPath=.githooks` são recusados, e `--no-verify` e `-n` do commit também
- E numa cópia que não é do kit, o caso de `pecas/opencode/plugins/safety-net.test.mjs:277-281` segue passando
- E a mutação de cada safety-net faz o teste dele falhar

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh > /dev/null`
   resultado: código 0. Os casos de cópia do kit sem ganchos recusam commit, push, `--no-verify` e `-n`.
2. `node pecas/opencode/plugins/safety-net.test.mjs > /dev/null`
   resultado: código 0. Inclui o caso fora da cópia do kit, em que `git commit --no-verify` passa.
3. `grep -q 'no-verify' pecas/claude/hooks/safety-net.test.sh && grep -q 'no-verify' pecas/opencode/plugins/safety-net.test.mjs`
   resultado: código 0. Os dois testes cobrem `--no-verify`.
4. Mutação do sh: `d=$(mktemp -d) && cp pecas/claude/hooks/safety-net.sh "$d/" && git checkout -q -- pecas/claude/hooks/safety-net.sh && { sh pecas/claude/hooks/safety-net.test.sh > /dev/null 2>&1; r=$?; cp "$d/safety-net.sh" pecas/claude/hooks/safety-net.sh; test $r -ne 0; }`
   resultado: código 0. Com a mudança desfeita, o teste do sh falha.
5. Mutação do js: `d=$(mktemp -d) && cp pecas/opencode/plugins/safety-net.js "$d/" && git checkout -q -- pecas/opencode/plugins/safety-net.js && { node pecas/opencode/plugins/safety-net.test.mjs > /dev/null 2>&1; r=$?; cp "$d/safety-net.js" pecas/opencode/plugins/safety-net.js; test $r -ne 0; }`
   resultado: código 0. Com a mudança desfeita, o teste do js falha.

#### AC-1713 — D3: `sh testar.sh` fora do CI, sem os ganchos ou sem a lista, falha com a instrução
- Então, com `core.hooksPath` diferente de `.githooks`, sai 1 com a instrução dos ganchos
- E com os ganchos e sem a lista configurada, sai 1 com a instrução `git config --global prumo.termos <arquivo>`
- E no CI (`GITHUB_ACTIONS=true`) a conferência não roda
- E a mutação faz a primeira verificação deixar de sair 1 com a instrução

Verificação:
1. `t=$(mktemp -d) && env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/nada sh testar.sh > "$t/out" 2>&1; test $? -eq 1 && grep -q 'core.hooksPath' "$t/out"`
   resultado: código 0. Saída com a instrução dos ganchos e código 1 do `testar.sh`.
2. `t=$(mktemp -d) && env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=.githooks sh testar.sh > "$t/out" 2>&1; test $? -eq 1 && grep -q 'git config --global prumo.termos' "$t/out"`
   resultado: código 0. Com os ganchos e sem a lista, a saída traz a instrução da lista.
3. `grep -q 'GITHUB_ACTIONS' testar.sh`
   resultado: código 0. A conferência é pulada no CI pelo sinal do runner.
4. Mutação: `d=$(mktemp -d) && cp testar.sh "$d/" && git checkout -q -- testar.sh && t=$(mktemp -d) && { env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/nada sh testar.sh > "$t/out" 2>&1; r=$?; cp "$d/testar.sh" testar.sh; test $r -ne 1 || ! grep -q 'core.hooksPath' "$t/out"; }`
   resultado: código 0. Com a mudança desfeita, a primeira verificação deixa de sair 1 com a instrução. A versão sem a conferência roda a suíte, por isso a execução é longa.

#### AC-1714 — D5: o script de preparo nunca imprime uma linha da lista; sem o segredo sai 1; o publicar o chama antes do publish
- Então `manutencao/preparar-lista-ci.sh` lê `PRUMO_TERMOS`, mascara cada linha com `::add-mask::` antes de qualquer uso, grava a lista com `umask 077`, configura `prumo.termos` e imprime só `preparar-lista-ci: lista pronta, N linhas`
- E fora das linhas `::add-mask::`, nem stdout nem stderr contêm linha da lista (teste com lista inventada)
- E sem a variável, sai 1 com a mensagem do dono
- E o `publicar.yml` chama o passo antes do `npm stage publish`, com `env: PRUMO_TERMOS: ${{ secrets.PRUMO_TERMOS }}`
- E o `testar.yml` usa o script em push e em pull request do próprio repositório, e `PRUMO_SO_PADROES` em pull request de fork
- E a mutação (um `set -x` injetado no script) faz o teste falhar

Verificação:
1. `sh tests/preparar-lista-ci.test.sh > /dev/null`
   resultado: código 0. O teste usa uma lista inventada de três linhas e confere que, fora das linhas `::add-mask::`, stdout e stderr não trazem nenhuma delas.
2. `env -u PRUMO_TERMOS sh manutencao/preparar-lista-ci.sh > /dev/null 2>&1; test $? -eq 1`
   resultado: código 0 da linha, porque o script sai 1.
3. `! grep -n 'set -x' manutencao/preparar-lista-ci.sh`
   resultado: código 0, sem nenhuma linha achada.
4. `a=$(grep -n 'preparar-lista-ci' .github/workflows/publicar.yml | head -1 | cut -d: -f1) && b=$(grep -n 'npm stage publish' .github/workflows/publicar.yml | head -1 | cut -d: -f1) && test -n "$a" && test -n "$b" && test "$a" -lt "$b"`
   resultado: código 0. O passo do script vem antes do `npm stage publish` (conferência estática).
5. `grep -q 'PRUMO_TERMOS: ${{ secrets.PRUMO_TERMOS }}' .github/workflows/publicar.yml && grep -q 'PRUMO_SO_PADROES' .github/workflows/testar.yml`
   resultado: código 0. O segredo entra só pelo `env` do passo, e o testar.yml tem o caminho de fork.
6. Mutação: `d=$(mktemp -d) && cp manutencao/preparar-lista-ci.sh "$d/" && { printf 'set -x\n' | cat - "$d/preparar-lista-ci.sh" > manutencao/preparar-lista-ci.sh; sh tests/preparar-lista-ci.test.sh > /dev/null 2>&1; r=$?; cp "$d/preparar-lista-ci.sh" manutencao/preparar-lista-ci.sh; test $r -ne 0; }`
   resultado: código 0. Com o `set -x` injetado, o teste falha.

#### AC-1715 — D6: a seção "Se um termo chegar ao GitHub" existe na documentação, com os sete passos, e a trava passa nela
- Então `docs/DOCUMENTACAO.md` tem a seção com os sete passos do D6, sem hash e sem termo
- E a mutação (a seção desfeita) faz a primeira verificação falhar

Verificação:
1. `grep -q '^## Se um termo chegar ao GitHub$' docs/DOCUMENTACAO.md`
   resultado: código 0.
2. `awk '/^## Se um termo chegar ao GitHub$/ {p = 1; next} /^## / {p = 0} p && /^[0-9]+\. / {n++} END {exit n != 7}' docs/DOCUMENTACAO.md`
   resultado: código 0. Há sete passos numerados dentro da seção.
3. `sh manutencao/verificar-generico.sh > /dev/null 2>&1`
   resultado: código 0 no ambiente de desenvolvimento, com a lista configurada. A trava confere a árvore inteira, incluindo a seção nova.
4. Mutação: `d=$(mktemp -d) && cp docs/DOCUMENTACAO.md "$d/" && git checkout -q -- docs/DOCUMENTACAO.md && { grep -q '^## Se um termo chegar ao GitHub$' docs/DOCUMENTACAO.md; r=$?; cp "$d/DOCUMENTACAO.md" docs/DOCUMENTACAO.md; test $r -ne 0; }`
   resultado: código 0. Sem a seção, a primeira verificação falha.

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 071226-cada-sinal-ensina-o-plano
justificativa: 6 tarefas; a trava sem lista (T-1708) vem antes do que depende dela (o pre-push, a conferência de testar.sh e a publicação); o safety-net, a documentação e o testar.sh escrevem arquivos disjuntos e saem na primeira etapa ou logo depois

### T-1708 — Sem lista, a trava recusa, e o modo explícito diz que a lista não foi usada [pendente]
- refs: AC-1708, AC-1709
- depende: -
- escreve: manutencao/verificar-generico.sh, manutencao/gerar-historico.py, tests/verificar-generico.test.sh, tests/gerar-historico.test.py
- possui: -
- le: -
- contexto: o D1 de `## Decisões` com as decisões do dono de 08/12/2026: a variável `PRUMO_SO_PADROES=1`, a mensagem do modo explícito, a mensagem de sem lista (sai 2 na trava e 1 no gerador, que a repassa). Ache o trecho pela linha `lista=$(git config --type=path --get prumo.termos` (`manutencao/verificar-generico.sh`). Nunca abra nem imprima o conteúdo da lista. Os testes montam a própria lista e isolam HOME e a configuração global.
- prova: os itens do AC-1708 e do AC-1709
- verifica: for a in AC-1708 AC-1709; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1709 — O pre-push recusa o envio com termo na história, e a tag `v*` com versão que tem termo [pendente]
- refs: AC-1710, AC-1711
- depende: T-1708
- motivo_depende: o pre-push chama o gerador com a lista e com a mensagem de sem lista da T-1708
- escreve: .githooks/pre-push, tests/pre-push.test.sh
- possui: -
- le: -
- contexto: o pre-push já sobe o intervalo inteiro (`--commits $local --not --remotes`), então o termo que entra e sai antes do envio aparece. Na tag `v*`, rodar `python3 manutencao/gerar-historico.py` direto (o npm desta máquina tem `ignore-scripts`) e recusar a tag se a trava acusar. O teste cria o repositório temporário e o remoto bare, isola HOME e monta a lista inventada no config do próprio repositório temporário. O teste é novo e entra na suíte sozinho (`testar.sh` pega `*.test.sh`).
- prova: os itens do AC-1710 e do AC-1711
- verifica: for a in AC-1710 AC-1711; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1710 — Os safety-nets sh e js recusam commit, push e --no-verify numa cópia do kit sem ganchos [pendente]
- refs: AC-1712
- depende: -
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.test.sh, pecas/opencode/plugins/safety-net.js, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: o D2 de `## Decisões`. Numa cópia do kit (reconhecida por `manutencao/verificar-generico.sh` e `.githooks/pre-push` na raiz do repositório do comando) sem `core.hooksPath=.githooks`, recusar `git commit`, `git push`, `--no-verify` e `-n` do commit; a mensagem diz o comando que liga os ganchos (`git config core.hooksPath .githooks`). Fora da cópia do kit nada muda: `safety-net.test.mjs:277-281` segue passando. Os testes ficam nos arquivos de teste existentes.
- prova: os itens do AC-1712
- verifica: for a in AC-1712; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: pleno
- decidir: pergunta: como achar a raiz do repositório do comando: git -C | cd && | subshell

### T-1711 — O testar.sh fora do CI exige ganchos e lista, com a instrução [pendente]
- refs: AC-1713
- depende: T-1708
- motivo_depende: a instrução da lista é a mesma mensagem da T-1708
- escreve: testar.sh
- possui: -
- le: -
- contexto: o D3 de `## Decisões`. Antes de rodar os harnesses, sair 1 se `core.hooksPath` não for `.githooks` (com a instrução dos ganchos) ou se `prumo.termos` não estiver configurado (com a instrução da lista). A conferência roda só fora do CI, e o sinal do runner é `GITHUB_ACTIONS`. Nada de `set -x` nem de imprimir a lista.
- prova: os itens do AC-1713
- verifica: for a in AC-1713; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1712 — A publicação e o testar.yml leem a lista do segredo com máscara, e o publicar chama o preparo antes do publish [pendente]
- refs: AC-1714
- depende: T-1708
- motivo_depende: o testar.yml em pull request de fork usa `PRUMO_SO_PADROES=1`, o modo explícito da T-1708
- escreve: manutencao/preparar-lista-ci.sh, tests/preparar-lista-ci.test.sh, .github/workflows/testar.yml, .github/workflows/publicar.yml
- possui: -
- le: -
- contexto: o D5 de `## Decisões` com as decisões do dono de 08/12/2026: o script `manutencao/preparar-lista-ci.sh`, as mensagens literais, o arquivo em `${RUNNER_TEMP:-${TMPDIR:-/tmp}}/prumo-termos` com `umask 077`, a máscara com `::add-mask::` por `printf` antes de qualquer uso, sem `set -x`. O `publicar.yml` chama o passo antes do `npm stage publish` com `env: PRUMO_TERMOS: ${{ secrets.PRUMO_TERMOS }}`. O `testar.yml` chama o script em push e em PR do próprio repositório e usa `PRUMO_SO_PADROES=1` em PR de fork (`github.event.pull_request.head.repo.fork == true`). O teste usa lista inventada e confere a saída linha a linha.
- prova: os itens do AC-1714
- verifica: for a in AC-1714; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1713 — A documentação ganha a seção "Se um termo chegar ao GitHub", sem hash e sem termo [pendente]
- refs: AC-1715
- depende: -
- escreve: docs/DOCUMENTACAO.md
- possui: -
- le: -
- contexto: a seção nova de `docs/DOCUMENTACAO.md`, com os sete passos do D6 de `## Decisões`, na ordem e com as palavras do dono. Sem hash, sem termo e sem nome de máquina. Ache o lugar pela seção de erro de montagem do próprio arquivo. O texto cita só "o incidente de 06-07/12/2026".
- prova: os itens do AC-1715
- verifica: for a in AC-1715; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -
```

## Comunicados

## Execução
