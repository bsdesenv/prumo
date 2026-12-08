# Nenhum termo chega ao GitHub: a trava sem lista recusa, os ganchos viram obrigação da IA, a tag e a publicação conferem o histórico com a lista

> **Ordem do dono em 08/12/2026: este plano entra na frente da fila; o 071226-2 passa a vir depois dele.**
> **Emenda em 08/12/2026, pelo juízo de direção, decidida pelo dono: três bloqueios, as correções e as notas; ver `## Conferência`.**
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
- Título e corpo de pull request, e notas de release: não passam pela trava neste plano. Ficam declarados como fora de escopo, e o juízo os tirou do D4.

## Decisões

**D1. Sem lista, recusa.** Na cópia do kit, a trava sai com erro no commit, no envio, na árvore e no gerador do pacote quando: a lista não está configurada; o caminho não existe; o arquivo é ilegível; ou a lista não tem nenhuma linha útil (só vazias ou comentários). Nesses casos sai 2 com a mensagem `verificar-generico: sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)`. Existe um único modo sem lista, que confere só os padrões: a variável `PRUMO_SO_PADROES=1`, e ela só vale com `GITHUB_ACTIONS=true` e `GITHUB_EVENT_NAME=pull_request`, que é o CI de pull request. Fora disso, `PRUMO_SO_PADROES=1` sai 2 com `verificar-generico: PRUMO_SO_PADROES só vale no CI de pull request`. No modo válido, a mensagem em stderr é `verificar-generico: modo só padrões (PRUMO_SO_PADROES=1); a lista não foi usada`, e a saída é 0. O gerador sem lista sai 1 e repassa a mensagem. Os testes seguem montando a própria lista; os de "sem lista" rodam com `env -u PRUMO_SO_PADROES`.

**D2. Ganchos obrigatórios para a IA.** Numa cópia do kit, o safety-net (Claude e OpenCode) recusa, em `git commit` e `git push`:

- `git commit` e `git push` quando `core.hooksPath` não aponta para `.githooks`;
- `--no-verify` (inclusive por prefixo, `--no-veri…`), e o `n` dentro de grupo curto do commit (`-n`, `-an`, `-nm`);
- `-c`, `--config-env`, `GIT_CONFIG_*` (COUNT, KEY, VALUE, PARAMETERS), `GIT_DIR`, `--git-dir` e `--work-tree`;
- comando que define `PRUMO_SO_PADROES` ou grava `prumo.termos`;
- `gh api` com `-X` PUT, POST, PATCH ou DELETE em endpoints de contents ou de git.

A mensagem diz o comando que liga os ganchos (`git config core.hooksPath .githooks`). O diretório do comando é resolvido nas formas `git -C X`, `cd X && git`, `cd X; git`, `(cd X && git …)`, `pushd X` e `env -C X`. A cópia do kit se reconhece por `manutencao/verificar-generico.sh` na raiz do repositório, OU por `remote.origin.url` de bsdesenv/prumo. O que escapa fica escrito aqui, e não é tarefa do executor: alias do git, `sh -c`, `xargs`, `find -exec` e `$VAR` não expandida, como em `pecas/claude/hooks/safety-net.sh:731-741`. Fora da cópia do kit nada muda: o caso de `safety-net.test.mjs:277-281` segue passando com o mesmo resultado.

**D3. O portão local exige ganchos e lista.** `sh testar.sh` fora do CI (sem `GITHUB_ACTIONS`) sai 1 com a instrução se o `core.hooksPath` efetivo (lido com `git config --get`) não for `.githooks`, ou se a trava não tem lista. Para a lista, o `testar.sh` pergunta à própria trava com `sh manutencao/verificar-generico.sh --tem-lista`, que sai 0 ou 2 sem imprimir caminho nem conteúdo. No CI essa conferência não roda. Cobre quem roda o portão numa cópia sem ganchos (ver Riscos que ficam).

**D4. A tag confere a mensagem e a árvore.** Ao enviar tag `v*`, o pre-push roda `sh manutencao/verificar-generico.sh --commit "$local"` com a lista, passa a mensagem da tag anotada (`git cat-file tag "$local"`) pelo modo `--mensagem`, e recusa a tag se a trava acusar. A conferência do pacote com o gerador não entra aqui: fica com o D5, que segura a publicação.

**D5. A publicação confere com a lista.** O `publicar.yml` e o `testar.yml` (este em push e em pull request do próprio repositório) leem a lista de um segredo do repositório, `PRUMO_TERMOS`. Antes de qualquer uso, o preparo `manutencao/preparar-lista-ci.sh` mascara cada linha com `::add-mask::`, emitido antes de qualquer outra saída, e só então rodam a trava completa. O segredo entra só no env do passo de preparo, nunca no do job. O `publicar.yml` roda o preparo, depois `sh manutencao/verificar-generico.sh --commit "$GITHUB_SHA"` com a lista, depois `sh testar.sh`, e o `npm stage publish` por último. Em cada perna do `testar.yml`, o preparo roda antes do `sh testar.sh`. Pull request de fork (`github.event.pull_request.head.repo.full_name != github.repository`) roda com `PRUMO_SO_PADROES=1` no lugar do preparo. Sem o segredo, o preparo sai 1 e o `publicar.yml` não publica. O preparo também sai 1 se `GITHUB_ACTIONS` não for `true`. Nenhum workflow usa `pull_request_target`. Gravar o segredo é passo do dono.

**D6. Procedimento de vazamento.** `docs/DOCUMENTACAO.md` ganha a seção "Se um termo chegar ao GitHub", sem hash e sem termo, com estes passos:

1. parar lançamentos;
2. corrigir a ponta;
3. apagar as execuções do Actions que acusaram, porque o log guarda o achado;
4. reescrever a história com `git filter-repo` e conferir árvores e contagens antes e depois;
5. desligar o `publicar.yml` durante o push com `--force-with-lease` e religar depois;
6. sincronizar cada cópia: `fetch`, `reset`, `reflog expire`, `gc` e a conferência com `cat-file`;
7. pedir ao suporte do GitHub a purga, com os dados que o suporte pede (repositório, número de PRs afetados, primeiro commit mudado, LFS, tipo do dado);
8. lançar versão nova e despublicar a afetada dentro de 72 h.

**D7. Varredura de segredos do GitHub.** O dono liga, no repositório, a varredura de segredos e o bloqueio de envio com os padrões do GitHub, que são grátis em repositório público. Isso não cobre os termos da lista, mas cobre chaves e tokens. É passo do dono.

**D8. Fora deste plano:** a mesma guarda para os projetos que instalam o prumo (padrões de segredo e lista própria do projeto) vira plano próprio, se o dono quiser.

**Ordem de subida.** A T-1708 e a T-1712 sobem no mesmo push, e só depois de o dono gravar o segredo `PRUMO_TERMOS`.

**Decisões do dono de 08/12/2026, da primeira versão, que seguem valendo.** A variável do modo explícito é `PRUMO_SO_PADROES=1`; o script de preparo é `manutencao/preparar-lista-ci.sh` e lê `PRUMO_TERMOS`. Não há tarefa de juiz: fica só o painel que o validador deriva dos caminhos de trava. `limite` do bloco: 3. O `depois:` do 071226-2 passa a citar este plano, no bloco `plano` e na prosa do cabeçalho.

## Riscos que ficam

- Pessoa ou ferramenta fora do Claude e do OpenCode, numa cópia sem os ganchos, só é pega pelo CI depois do envio. O D3 cobre quem roda o portão; o D1 só age quando o gancho roda.
- Os escapes do D2 (alias do git, `sh -c`, `xargs`, `find -exec`, `$VAR` não expandida) não são barrados pelo safety-net. Quem os usa cai no pre-commit e no pre-push, que olham o conteúdo, não o comando.

## Passos do dono

Estes passos não são tarefas do executor. Quem executa o plano os lista ao dono e não os faz.

- Gravar o segredo `PRUMO_TERMOS` (D5), com `gh secret set PRUMO_TERMOS -R bsdesenv/prumo < <arquivo da lista>`. Só depois disso sobem a T-1708 e a T-1712.
- Ligar, no repositório, a varredura de segredos e o bloqueio de envio com os padrões do GitHub (D7).
- Em cada ambiente que trabalha no kit: configurar a lista com `git config --global prumo.termos <arquivo>` e rodar `python3 manutencao/ligar-no-kit.py`.

## Conferência

Juízo de direção sobre a versão anterior, decidido pelo dono em 08/12/2026. Um achado por linha: acolhido, ou dispensado com o motivo.

1. BLOQUEIA, acolhido: D1 ganha a lista sem linha útil (sai 2), o modo só padrões só no CI de pull request, a mensagem de falta nova e a regra do safety-net para `PRUMO_SO_PADROES` e `prumo.termos` (D2); cada regra tem caso e mutação (AC-1708, AC-1712).
2. CORRIGE, acolhido: exceção cita `<glob>:termo-sha256:<hash>`, e o próprio arquivo de exceções passa pela camada de termos (AC-1716); a conversão das exceções atuais é tarefa do mecânico, com script descartável que imprime só número de linha e hash (T-1714, AC-1719). O caminho do arquivo é `verificar-generico.permitidos` na raiz do kit, e não em `manutencao/`, como o juízo citou.
3. CORRIGE, acolhido: D2 traz as formas de `-c`, `--config-env`, `GIT_CONFIG_*`, `GIT_DIR`, `--git-dir`, `--work-tree`, `--no-veri…`, `-an`, `-nm`, `gh api` e a resolução do diretório; reconhecimento por `verificar-generico.sh` OU `remote.origin.url` (AC-1712); escapes escritos (Riscos).
4. CORRIGE, acolhido: `publicar.yml` roda `--commit "$GITHUB_SHA"` depois do preparo e antes de `sh testar.sh`; o pre-push de tag roda `--commit "$local"` (D5, D4; AC-1714, AC-1711). `--commit REV` já existe na trava.
5. CORRIGE, acolhido: a mensagem da tag anotada passa pelo `--mensagem` (D4, AC-1711); título e corpo de PR e notas de release ficam em Fora de escopo.
6. NOTA, acolhida: seção Riscos que ficam.
7. BLOQUEIA, acolhido: T-1708 escreve também os testes de empacotamento, portas e atualização, e a T-1712 escreve `tests/publicacao.test.sh`; testes que rodam o gerador ou o npm pack montam lista inventada na configuração isolada; o "sem lista" roda com `env -u PRUMO_SO_PADROES`; a regra do `publicacao.test.sh` muda para exatamente um `secrets.` (o `PRUMO_TERMOS`) no env do passo de preparo, sem `PRUMO_SO_PADROES` no `publicar.yml`; a ordem de subida está acima (AC-1714).
8. NOTA, acolhida: os casos de `tests/verificar-generico.test.sh` (:83-84, :133-138, :208) e de `tests/gerar-historico.test.py` (:184-185) mudam (T-1708).
9. CORRIGE, acolhido: o gerador sai do escreve da T-1708, porque já transforma o código 2 em 1; AC-1709 vira prova de integração; a mutação fica na trava (AC-1708).
10. CORRIGE, acolhido: o `safety-net.js` sai do escreve da T-1710, porque só repassa ao sh; o `safety-net.test.mjs` fica como integração, com o caso de :281 mantendo o resultado fora da cópia do kit; os casos novos rodam em cópias temporárias (AC-1712).
11. CORRIGE, acolhido: a mutação do AC-1710 troca a faixa do pre-push por `--commit "$local"`, e o caso "entra e sai" tem de falhar.
12. CORRIGE, acolhido: cada item do AC-1708 confere também a mensagem no stderr, com `env -u PRUMO_SO_PADROES`, exceto o item do modo válido, que põe a variável de propósito.
13. CORRIGE, acolhido: o modo `--tem-lista` (AC-1718); o `testar.sh` lê o `core.hooksPath` efetivo com `git config --get` (AC-1713); os testes isolam HOME, XDG_CONFIG_HOME e GIT_CONFIG_GLOBAL.
14. CORRIGE, acolhido: AC-1714 confere a ordem do preparo antes do `--commit` e do `sh testar.sh`, o segredo só no env do passo e os `::add-mask::` antes de qualquer outra saída.
15. NOTA, acolhida: as mutações são itens numerados executáveis, rodados antes do commit da tarefa.
16. NOTA, acolhida: AC-1715 confere a seção no arquivo em disco, e um item confere que ela não tem hash de 40 caracteres hexadecimais.
17. BLOQUEIA, acolhido: o preparo sai 1 sem `GITHUB_ACTIONS=true`; o teste isola HOME, GIT_CONFIG_GLOBAL, GIT_CONFIG_NOSYSTEM e RUNNER_TEMP, e compara o sha256 de `git config --global --get prumo.termos` antes e depois, sem imprimir o valor (AC-1714).
18. CORRIGE, acolhido e ampliado: a trava nunca imprime o texto casado, em ambiente nenhum; a saída é `arquivo:linha: termo da lista local (linha N da lista)`; o teste usa uma ERE e uma variação de caixa (AC-1717); o D6 ganha o passo de apagar as execuções do Actions que acusaram (passo 3).
19. NOTA, acolhida: a condição de fork vira `github.event.pull_request.head.repo.full_name != github.repository`; `tests/publicacao.test.sh` confere que nenhum workflow usa `pull_request_target` (AC-1714).
20. NOTA, acolhida pela ordem do item 7: a ordem de subida está em Decisões.
21. NOTA, sem ação: registrada, nada a fazer.
22. NOTA de excesso, acolhida em parte: o safety-net.js e o gerador saem (itens 9 e 10); o D4 perde o gerador na tag, porque o D5 segura o pacote; o D3 fica, porque cobre quem roda o portão numa cópia sem ganchos.
23. NOTA, dispensada: a versão do incidente não existe mais na história reescrita, e o pacote da 1.5.1 gerado com a lista saiu com zero achados. A despublicação da 1.5.0 corre fora deste plano, e não há tarefa de executor para ela.

## Critérios de aceite

As mutações desfazem a mudança para a versão de HEAD antes do commit da tarefa, e verificam que o teste falha. Cada mutação está como item numerado, para o verifica rodar.

#### AC-1708 — D1: sem lista, a trava recusa com a mensagem nova; o modo só padrões vale só no CI de pull request
- Então, sem `prumo.termos` e sem o arquivo padrão, a trava sai 2 com a mensagem de falta nos modos de árvore, de commit, de envio e de histórico
- E uma lista sem nenhuma linha útil sai 2 com a mesma mensagem de falta
- E um caminho inexistente, ou um arquivo ilegível, sai 2 com a mesma mensagem de falta
- E `PRUMO_SO_PADROES=1` fora do CI de pull request sai 2 com `só vale no CI de pull request`
- E no CI de pull request, `PRUMO_SO_PADROES=1` sai 0 e diz `a lista não foi usada`
- E a mutação (a trava desfeita para a versão de HEAD) faz `tests/verificar-generico.test.sh` falhar

Verificação:
1. `t=$(mktemp -d) && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)' "$t/err"`
   resultado: código 2 e a mensagem de falta no stderr, no modo de árvore.
2. `t=$(mktemp -d) && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh --commit HEAD > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)' "$t/err"`
   resultado: código 2 e a mensagem de falta no modo de commit.
3. `t=$(mktemp -d) && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh --commits HEAD --not --remotes=origin > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)' "$t/err"`
   resultado: código 2 e a mensagem de falta no modo de envio.
4. `t=$(mktemp -d) && mkdir "$t/objetos" && echo '{"formato": 1, "pecas": []}' > "$t/pecas.json" && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh --historico "$t" > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)' "$t/err"`
   resultado: código 2 e a mensagem de falta no modo de histórico.
5. `t=$(mktemp -d) && printf '\n# so comentario\n' > "$t/lista" && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: sem a lista de termos' "$t/err"`
   resultado: código 2 com uma lista que só tem linhas vazias e comentário.
6. `t=$(mktemp -d) && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/nao-existe" HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: sem a lista de termos' "$t/err"`
   resultado: código 2 com o caminho da lista inexistente.
7. `t=$(mktemp -d) && printf 'x\n' > "$t/lista" && chmod 000 "$t/lista" && if [ "$(id -u)" -eq 0 ]; then exit 0; fi; env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: sem a lista de termos' "$t/err"`
   resultado: código 2 com o arquivo ilegível. Como root a permissão não se aplica, e o item passa sem rodar.
8. `t=$(mktemp -d) && env -u GITHUB_ACTIONS -u GITHUB_EVENT_NAME PRUMO_SO_PADROES=1 GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: PRUMO_SO_PADROES só vale no CI de pull request' "$t/err"`
   resultado: código 2 com `PRUMO_SO_PADROES=1` fora do CI.
9. `t=$(mktemp -d) && env GITHUB_ACTIONS=true GITHUB_EVENT_NAME=push PRUMO_SO_PADROES=1 GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'só vale no CI de pull request' "$t/err"`
   resultado: código 2 com `PRUMO_SO_PADROES=1` no CI de push, que não é pull request.
10. `t=$(mktemp -d) && env GITHUB_ACTIONS=true GITHUB_EVENT_NAME=pull_request PRUMO_SO_PADROES=1 GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 0 && grep -qF 'verificar-generico: modo só padrões (PRUMO_SO_PADROES=1); a lista não foi usada' "$t/err"`
   resultado: código 0 e a mensagem do modo válido no stderr. A variável é posta de propósito neste item.
11. Mutação: `d=$(mktemp -d) && cp manutencao/verificar-generico.sh "$d/" && git checkout -q -- manutencao/verificar-generico.sh && { sh tests/verificar-generico.test.sh > /dev/null 2>&1; r=$?; cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; test $r -ne 0; }`
   resultado: código 0. Com a mudança desfeita, o teste falha, e o arquivo volta ao estado da tarefa.

#### AC-1709 — D1: o gerador do pacote sem lista sai 1 e repassa a mensagem; com lista e termo plantado, falha; sem termo, passa
- Então `manutencao/gerar-historico.py` sai 1 e repassa a mensagem de falta sem lista; com lista e um objeto plantado com termo sai 1 com o achado; sem termo sai 0
- E o teste roda o gerador de verdade, com a trava de verdade, na configuração isolada

Verificação:
1. `env -u PRUMO_SO_PADROES python3 tests/gerar-historico.test.py > /dev/null`
   resultado: código 0. O teste de integração cobre os três casos.
2. `grep -qF 'sem a lista de termos' tests/gerar-historico.test.py && grep -qF 'GIT_CONFIG_GLOBAL' tests/gerar-historico.test.py`
   resultado: código 0. O teste confere a mensagem repassada e isola a configuração global.

#### AC-1710 — D4: numa sequência de commits em que o termo entra e sai antes do envio, o push é recusado
- Então o `.githooks/pre-push` recusa o envio quando algum commit que sobe tem termo, mesmo que um commit seguinte o tire, e o remoto bare fica sem a ref
- E o teste prova isso com repositório temporário e remoto bare, com HOME isolado e a lista montada no próprio repositório temporário
- E a mutação (a faixa do pre-push trocada por `--commit "$local"`) faz o caso "entra e sai" falhar

Verificação:
1. `sh tests/pre-push.test.sh > /dev/null`
   resultado: código 0. O teste cria o repositório temporário e o remoto bare, faz os commits com o termo entrando e saindo, tenta o push e confere a recusa.
2. `grep -qF 'bare' tests/pre-push.test.sh`
   resultado: código 0. O teste usa remoto bare.
3. Mutação: `d=$(mktemp -d) && cp .githooks/pre-push "$d/" && sed 's/--commits "\$local" --not --remotes="\$1"/--commit "$local"/' "$d/pre-push" > .githooks/pre-push; m=$(grep -c -F -- '--commit "$local"' .githooks/pre-push); if [ "$m" -ge 1 ]; then sh tests/pre-push.test.sh > /dev/null 2>&1; r=$?; else r=0; fi; cp "$d/pre-push" .githooks/pre-push; test "$m" -ge 1 && test "$r" -ne 0`
   resultado: código 0. A troca de faixa por `--commit` aconteceu, e o caso "entra e sai" falha. Se a troca não achar a chamada da faixa, o item sai 1, e o executor ajusta o padrão do sed.

#### AC-1711 — D4: o push de tag `v*` confere a árvore com `--commit` e a mensagem da tag com `--mensagem`
- Então o pre-push, ao subir `refs/tags/v*`, roda `--commit "$local"` com a lista e passa a mensagem da tag anotada pelo `--mensagem`, e recusa a tag se a trava acusar
- E o teste tem o caso de tag com termo na mensagem (recusada), o de tag com versão que tem termo na árvore (recusada) e o de tag limpa (aceita)
- E a mutação (a linha do `--mensagem` tirada do pre-push) faz o teste falhar

Verificação:
1. `sh tests/pre-push.test.sh > /dev/null`
   resultado: código 0. Os três casos de tag estão no teste.
2. `grep -qF -- '--mensagem' .githooks/pre-push && grep -qF -- '--commit' .githooks/pre-push`
   resultado: código 0. O pre-push usa os dois modos.
3. Mutação: `d=$(mktemp -d) && cp .githooks/pre-push "$d/" && grep -v -F -- '--mensagem' "$d/pre-push" > .githooks/pre-push; sh tests/pre-push.test.sh > /dev/null 2>&1; r=$?; cp "$d/pre-push" .githooks/pre-push; test $r -ne 0`
   resultado: código 0. Sem a linha do `--mensagem`, o teste falha, e o arquivo volta.

#### AC-1712 — D2: nos safety-nets, numa cópia do kit, os comandos das formas listadas são recusados; fora da cópia, nada muda
- Então, numa cópia do kit sem `core.hooksPath=.githooks`, o safety-net recusa `git commit` e `git push`, e também `--no-verify` (inclusive por prefixo), `-n`, `-an` e `-nm`
- E recusa `-c`, `--config-env`, `GIT_CONFIG_*`, `GIT_DIR`, `--git-dir`, `--work-tree`, o comando que define `PRUMO_SO_PADROES` ou grava `prumo.termos`, e `gh api` com `-X` PUT, POST, PATCH ou DELETE em contents ou git
- E resolve o diretório em `git -C X`, `cd X && git`, `cd X; git`, `(cd X && git …)`, `pushd X` e `env -C X`, e reconhece a cópia do kit por `manutencao/verificar-generico.sh` ou por `remote.origin.url` de bsdesenv/prumo
- E fora da cópia do kit nada muda: o caso de `safety-net.test.mjs:277-281` segue passando com o mesmo resultado, e todos os casos de cópia rodam em cópias temporárias, sem depender da raiz real
- E a mutação do safety-net sh faz o teste dele falhar

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh > /dev/null`
   resultado: código 0. Os casos de cópia do kit em pasta temporária passam.
2. `node pecas/opencode/plugins/safety-net.test.mjs > /dev/null`
   resultado: código 0. Integração pelo plugin: o js só repassa ao sh, e o caso de :281 segue passando fora da cópia do kit.
3. `grep -qF -- '--no-veri' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'GIT_CONFIG_' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'PRUMO_SO_PADROES' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'prumo.termos' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'gh api' pecas/claude/hooks/safety-net.test.sh && grep -qF -- '-an' pecas/claude/hooks/safety-net.test.sh`
   resultado: código 0. Os casos das famílias de bloqueio estão no teste.
4. `grep -qF -- 'pushd' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'env -C' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'remote.origin.url' pecas/claude/hooks/safety-net.test.sh`
   resultado: código 0. Os casos de resolução do diretório e de reconhecimento da cópia estão no teste.
5. Mutação: `d=$(mktemp -d) && cp pecas/claude/hooks/safety-net.sh "$d/" && git checkout -q -- pecas/claude/hooks/safety-net.sh && { sh pecas/claude/hooks/safety-net.test.sh > /dev/null 2>&1; r=$?; cp "$d/safety-net.sh" pecas/claude/hooks/safety-net.sh; test $r -ne 0; }`
   resultado: código 0. Com a mudança desfeita, o teste do sh falha.

#### AC-1713 — D3: `sh testar.sh` fora do CI, sem os ganchos ou sem a lista, sai 1 com a instrução, antes de rodar os harnesses
- Então, com o `core.hooksPath` efetivo diferente de `.githooks`, sai 1 com a instrução dos ganchos
- E com os ganchos e sem lista, sai 1 com a instrução `git config --global prumo.termos <arquivo>`
- E `manutencao/verificar-generico.sh --tem-lista` sai 0 com lista usável e 2 sem, sem imprimir caminho nem conteúdo
- E no CI (`GITHUB_ACTIONS=true`) a conferência não roda, e o testar.sh lê o `core.hooksPath` com `git config --get`
- E a mutação (o testar.sh desfeito para a versão de HEAD) faz a primeira verificação deixar de sair 1 com a instrução

Verificação:
1. `t=$(mktemp -d) && env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/nada sh testar.sh > "$t/out" 2>&1; test $? -eq 1 && grep -qF 'core.hooksPath' "$t/out"`
   resultado: código 0. Saída com a instrução dos ganchos e código 1 do testar.sh.
2. `t=$(mktemp -d) && env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=.githooks sh testar.sh > "$t/out" 2>&1; test $? -eq 1 && grep -qF 'git config --global prumo.termos' "$t/out"`
   resultado: código 0. Com os ganchos e sem lista, a saída traz a instrução da lista.
3. `t=$(mktemp -d) && printf 'termo-de-teste\n' > "$t/lista" && env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" sh manutencao/verificar-generico.sh --tem-lista > "$t/out" 2>&1; test $? -eq 0 && test ! -s "$t/out"`
   resultado: código 0 e nenhuma saída, com lista usável.
4. `t=$(mktemp -d) && env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh --tem-lista > "$t/out" 2>&1; test $? -eq 2 && test ! -s "$t/out"`
   resultado: código 2 e nenhuma saída, sem lista.
5. `grep -qF 'GITHUB_ACTIONS' testar.sh && grep -qF 'git config --get core.hooksPath' testar.sh`
   resultado: código 0. A conferência é pulada no CI pelo sinal do runner, e o hooksPath é lido com `git config --get`.
6. Mutação: `d=$(mktemp -d) && cp testar.sh "$d/" && git checkout -q -- testar.sh && t=$(mktemp -d) && { env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/nada sh testar.sh > "$t/out" 2>&1; r=$?; cp "$d/testar.sh" testar.sh; test $r -ne 1 || ! grep -qF 'core.hooksPath' "$t/out"; }`
   resultado: código 0. Com a mudança desfeita, a primeira verificação deixa de sair 1 com a instrução. A versão sem a conferência roda a suíte, por isso a execução é longa.

#### AC-1714 — D5: o preparo nunca imprime uma linha da lista, sai 1 sem o segredo ou sem o CI, e o publicar e o testar o chamam na ordem certa
- Então `manutencao/preparar-lista-ci.sh` sai 1 com a mensagem do dono sem `PRUMO_TERMOS` ou sem `GITHUB_ACTIONS=true`
- E o teste com lista inventada confere que, fora das linhas `::add-mask::`, stdout e stderr não trazem linha da lista
- E cada `::add-mask::` é a primeira saída do script, e o script não tem `set -x`
- E o `publicar.yml` roda o preparo, depois `--commit "$GITHUB_SHA"`, depois `sh testar.sh`, e só então o `npm stage publish`; o `secrets.PRUMO_TERMOS` aparece uma vez, no env do passo de preparo, e nenhum `PRUMO_SO_PADROES` aparece nele
- E cada perna do `testar.yml` roda o preparo antes do `sh testar.sh`, e o pull request de fork usa `PRUMO_SO_PADROES=1` com a condição `full_name != github.repository`
- E o teste isola HOME, GIT_CONFIG_GLOBAL, GIT_CONFIG_NOSYSTEM e RUNNER_TEMP, e confere pelo sha256 que a configuração global não mudou, sem imprimir o valor
- E a mutação (um `set -x` injetado no script) faz o teste falhar

Verificação:
1. `t=$(mktemp -d) && env -u GITHUB_ACTIONS -u PRUMO_TERMOS HOME="$t" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 RUNNER_TEMP="$t" sh manutencao/preparar-lista-ci.sh > /dev/null 2> "$t/err"; test $? -eq 1 && grep -qF 'sem a lista não se publica' "$t/err"`
   resultado: código 0. O preparo sai 1 sem o segredo e sem o CI.
2. `sh tests/preparar-lista-ci.test.sh > /dev/null`
   resultado: código 0. O teste usa uma lista inventada de três linhas e confere que, fora das linhas `::add-mask::`, stdout e stderr não trazem nenhuma delas, e que a configuração global não mudou pelo sha256.
3. `! grep -n 'set -x' manutencao/preparar-lista-ci.sh`
   resultado: código 0, sem nenhuma linha achada.
4. `a=$(grep -n 'preparar-lista-ci' .github/workflows/publicar.yml | head -1 | cut -d: -f1) && c=$(grep -n -F -- '--commit "$GITHUB_SHA"' .github/workflows/publicar.yml | head -1 | cut -d: -f1) && t=$(grep -n 'sh testar.sh' .github/workflows/publicar.yml | head -1 | cut -d: -f1) && p=$(grep -n 'npm stage publish' .github/workflows/publicar.yml | head -1 | cut -d: -f1) && test -n "$a" && test -n "$c" && test -n "$t" && test -n "$p" && test "$a" -lt "$c" && test "$c" -lt "$t" && test "$t" -lt "$p"`
   resultado: código 0. A ordem é preparo, `--commit`, `testar.sh`, publish.
5. `test "$(grep -c 'secrets.PRUMO_TERMOS' .github/workflows/publicar.yml)" -eq 1 && ! grep -q 'PRUMO_SO_PADROES' .github/workflows/publicar.yml`
   resultado: código 0. O segredo aparece uma vez, e o publicar não tem o modo de fork.
6. `sh tests/publicacao.test.sh > /dev/null`
   resultado: código 0. O teste confere a regra nova do `secrets.` e a ausência de `pull_request_target` em todo workflow.
7. Mutação: `d=$(mktemp -d) && cp manutencao/preparar-lista-ci.sh "$d/" && { printf 'set -x\n' | cat - "$d/preparar-lista-ci.sh" > manutencao/preparar-lista-ci.sh; sh tests/preparar-lista-ci.test.sh > /dev/null 2>&1; r=$?; cp "$d/preparar-lista-ci.sh" manutencao/preparar-lista-ci.sh; test $r -ne 0; }`
   resultado: código 0. Com o `set -x` injetado, o teste falha.

#### AC-1715 — D6: a seção "Se um termo chegar ao GitHub" existe no arquivo em disco, com os oito passos, sem hash, e a trava passa nela
- Então `docs/DOCUMENTACAO.md`, no arquivo em disco, tem a seção com os oito passos do D6, na ordem
- E a seção não tem nenhum hash de 40 caracteres hexadecimais
- E a trava passa na árvore com a lista configurada
- E a mutação (a seção desfeita) faz a primeira verificação falhar

Verificação:
1. `grep -qx '## Se um termo chegar ao GitHub' docs/DOCUMENTACAO.md`
   resultado: código 0.
2. `awk '/^## Se um termo chegar ao GitHub$/ {p = 1; next} /^## / {p = 0} p && /^[0-9]+\. / {n++} END {exit n != 8}' docs/DOCUMENTACAO.md`
   resultado: código 0. Há oito passos numerados dentro da seção.
3. `! awk '/^## Se um termo chegar ao GitHub$/ {p = 1; next} /^## / {p = 0} p' docs/DOCUMENTACAO.md | grep -Eq '[0-9a-f]{40}'`
   resultado: código 0. Nenhum hash de 40 caracteres hexadecimais dentro da seção.
4. `sh manutencao/verificar-generico.sh > /dev/null 2>&1`
   resultado: código 0 no ambiente de desenvolvimento, com a lista configurada. A trava confere a árvore inteira, incluindo a seção nova.
5. Mutação: `d=$(mktemp -d) && cp docs/DOCUMENTACAO.md "$d/" && git checkout -q -- docs/DOCUMENTACAO.md && { grep -qx '## Se um termo chegar ao GitHub' docs/DOCUMENTACAO.md; r=$?; cp "$d/DOCUMENTACAO.md" docs/DOCUMENTACAO.md; test $r -ne 0; }`
   resultado: código 0. Sem a seção, a primeira verificação falha.

#### AC-1716 — D1 e a camada de termos: a exceção cita o sha256 da linha da lista, e não o texto
- Então a trava aceita a exceção `<glob>:termo-sha256:<hash>` quando o hash é o sha256 de uma linha da lista, e recusa o hash que não casa
- E uma exceção de texto, no formato antigo, não passa como exceção de termo
- E a mutação (o casamento por hash desfeito, com a trava na versão de HEAD) faz o teste falhar

Verificação:
1. `sh tests/verificar-generico.test.sh > /dev/null`
   resultado: código 0. O teste tem os casos de hash que casa, de hash que não casa e de texto no formato antigo.
2. `grep -qF 'termo-sha256:' tests/verificar-generico.test.sh`
   resultado: código 0. O teste usa o formato novo.
3. Mutação: `d=$(mktemp -d) && cp manutencao/verificar-generico.sh "$d/" && git checkout -q -- manutencao/verificar-generico.sh && { sh tests/verificar-generico.test.sh > /dev/null 2>&1; r=$?; cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; test $r -ne 0; }`
   resultado: código 0. Com a mudança desfeita, o teste falha.

#### AC-1717 — D1 e a camada de termos: a trava nunca imprime o texto casado
- Então a saída de um achado de termo da lista é `arquivo:linha: termo da lista local (linha N da lista)`, sem o texto casado, em ambiente nenhum
- E o teste usa uma ERE e uma variação de caixa do termo de teste, e confere que a saída não contém o texto casado
- E a mutação (a impressão do texto casado de volta) faz o teste falhar

Verificação:
1. `sh tests/verificar-generico.test.sh > /dev/null`
   resultado: código 0. O teste confere a saída com a ERE e com a caixa trocada.
2. `grep -qF 'termo da lista local (linha' tests/verificar-generico.test.sh`
   resultado: código 0. O teste confere a forma da saída.
3. Mutação: `d=$(mktemp -d) && cp manutencao/verificar-generico.sh "$d/" && git checkout -q -- manutencao/verificar-generico.sh && { sh tests/verificar-generico.test.sh > /dev/null 2>&1; r=$?; cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; test $r -ne 0; }`
   resultado: código 0. Com a versão de HEAD, o teste falha.

#### AC-1718 — D3: o modo `--tem-lista` diz se há lista, sem imprimir caminho nem conteúdo
- Então `sh manutencao/verificar-generico.sh --tem-lista` sai 0 com lista usável e 2 sem, e em nenhum dos dois casos imprime caminho nem conteúdo
- E a mutação (o modo `--tem-lista` desfeito) faz o item de lista usável deixar de sair 0

Verificação:
1. `t=$(mktemp -d) && printf 'termo-de-teste\n' > "$t/lista" && env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" sh manutencao/verificar-generico.sh --tem-lista > "$t/out" 2>&1; test $? -eq 0 && test ! -s "$t/out"`
   resultado: código 0 e saída vazia, com lista usável.
2. `t=$(mktemp -d) && env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh --tem-lista > "$t/out" 2>&1; test $? -eq 2 && test ! -s "$t/out"`
   resultado: código 2 e saída vazia, sem lista.
3. Mutação: `d=$(mktemp -d) && cp manutencao/verificar-generico.sh "$d/" && git checkout -q -- manutencao/verificar-generico.sh && t=$(mktemp -d) && printf 'termo-de-teste\n' > "$t/lista" && { env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" sh manutencao/verificar-generico.sh --tem-lista > /dev/null 2>&1; r=$?; cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; test $r -ne 0; }`
   resultado: código 0. Com a versão de HEAD, o modo não existe e o item de lista usável não sai 0.

#### AC-1719 — D1 e a camada de termos: o arquivo de exceções não tem texto de termo, e a trava passa nele
- Então `verificar-generico.permitidos` tem as exceções que casavam termo no formato `<glob>:termo-sha256:<hash>`
- E a trava passa na árvore com a lista configurada
- E a mutação (o arquivo de volta à versão de HEAD, com texto) faz a trava falhar

Verificação:
1. `test "$(grep -cE 'termo-sha256:[0-9a-f]{64}' verificar-generico.permitidos)" -ge 1`
   resultado: código 0. Há exceções no formato novo.
2. `sh manutencao/verificar-generico.sh > /dev/null 2>&1`
   resultado: código 0 com a lista configurada.
3. Mutação: `d=$(mktemp -d) && cp verificar-generico.permitidos "$d/" && git checkout -q -- verificar-generico.permitidos && { sh manutencao/verificar-generico.sh > /dev/null 2>&1; r=$?; cp "$d/verificar-generico.permitidos" verificar-generico.permitidos; test $r -ne 0; }`
   resultado: código 0. Com o texto de volta, a trava falha, e o arquivo volta ao estado da tarefa.

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 071226-cada-sinal-ensina-o-plano
justificativa: 6 tarefas; a trava (T-1708) vem antes do que depende dela (o pre-push, a conferência do testar.sh, o preparo e a publicação, e a conversão das exceções); o safety-net, o script de preparo e a documentação escrevem arquivos disjuntos e saem na primeira etapa ou logo depois

### T-1708 — Sem lista, a trava recusa, o modo só padrões vale no CI de PR, a exceção cita hash, e a trava nunca imprime o texto casado [pendente]
- refs: AC-1708, AC-1709, AC-1716, AC-1717, AC-1718
- depende: -
- escreve: manutencao/verificar-generico.sh, tests/verificar-generico.test.sh, tests/gerar-historico.test.py, tests/empacotamento.test.sh, tests/portas.test.sh, tests/atualizar.test.py, tests/atualizar-caracterizacao.test.py
- possui: -
- le: -
- contexto: o D1 de `## Decisões`, com as mensagens literais do texto. Na trava: a lista sem linha útil sai 2; o modo `PRUMO_SO_PADROES=1` vale só com `GITHUB_ACTIONS=true` e `GITHUB_EVENT_NAME=pull_request`; o modo `--tem-lista` (sai 0 ou 2, sem imprimir nada); o modo `--commit REV` resolve `REV^{commit}` antes de conferir, porque a tag anotada aponta para um objeto de tag; a exceção no formato `<glob>:termo-sha256:<hash>`, com o hash do sha256 da linha da lista, e o próprio arquivo de exceções passa pela camada de termos; a saída de achado de termo é `arquivo:linha: termo da lista local (linha N da lista)`. Nos testes: os casos "sem lista passa" de `tests/verificar-generico.test.sh:83-84` e `:208` e de `tests/gerar-historico.test.py:184-185` mudam; os casos de `:133-138` viram o modo só padrões com `GITHUB_ACTIONS=true` e `GITHUB_EVENT_NAME=pull_request`; os testes que rodam o gerador ou o npm pack montam lista inventada na configuração isolada; o "sem lista" roda com `env -u PRUMO_SO_PADROES`. Nunca abrir nem imprimir o conteúdo da lista. O gerador não é editado.
- prova: os itens do AC-1708, do AC-1709, do AC-1716, do AC-1717 e do AC-1718
- verifica: for a in AC-1708 AC-1709 AC-1716 AC-1717 AC-1718; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1709 — O pre-push recusa o envio com termo na história, e a tag com termo na árvore ou na mensagem [pendente]
- refs: AC-1710, AC-1711
- depende: T-1708
- motivo_depende: o pre-push chama a trava com `--commit` e com `--mensagem`, e a trava com esses modos e com o hash de exceção é a da T-1708
- escreve: .githooks/pre-push, tests/pre-push.test.sh
- possui: -
- le: -
- contexto: o pre-push de branch continua com `--commits $local --not --remotes` (a faixa que pega o termo que entra e sai). O pre-push de tag `v*` roda `sh manutencao/verificar-generico.sh --commit "$local"` com a lista, passa `git cat-file tag "$local"` pelo `--mensagem` (arquivo temporário) e recusa a tag se a trava acusar. Não roda o gerador do pacote na tag: isso fica com o D5. O teste cria o repositório temporário e o remoto bare, isola HOME e monta a lista inventada no config do próprio repositório temporário. O teste é novo e entra na suíte sozinho (`testar.sh` pega `*.test.sh`).
- prova: os itens do AC-1710 e do AC-1711
- verifica: for a in AC-1710 AC-1711; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1710 — Os safety-nets recusam, numa cópia do kit, as formas de escape listadas no D2 [pendente]
- refs: AC-1712
- depende: -
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.test.sh, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: o D2 de `## Decisões`, com as formas de resolução (`git -C X`, `cd X && git`, `cd X; git`, `(cd X && git …)`, `pushd X`, `env -C X`), as famílias de bloqueio (`-c`, `--config-env`, `GIT_CONFIG_*`, `GIT_DIR`, `--git-dir`, `--work-tree`, `--no-veri…`, `-n` e `n` em grupo curto, a definição de `PRUMO_SO_PADROES`, a gravação de `prumo.termos`, `gh api` com `-X` de escrita em contents ou git) e o reconhecimento da cópia do kit (`manutencao/verificar-generico.sh` OU `remote.origin.url` de bsdesenv/prumo). A mensagem diz `git config core.hooksPath .githooks`. O caso de `safety-net.test.mjs:277-281` segue com o mesmo resultado (fora da cópia do kit). O `safety-net.js` não é editado: só repassa ao sh. Todos os casos novos rodam em cópias temporárias.
- prova: os itens do AC-1712
- verifica: for a in AC-1712; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1711 — O testar.sh fora do CI exige ganchos e lista, com a instrução, e pergunta à trava se há lista [pendente]
- refs: AC-1713
- depende: T-1708
- motivo_depende: o testar.sh chama `sh manutencao/verificar-generico.sh --tem-lista`, modo que a T-1708 cria
- escreve: testar.sh
- possui: -
- le: -
- contexto: o D3 de `## Decisões`. Antes de rodar os harnesses, sair 1 se o `core.hooksPath` efetivo (`git config --get core.hooksPath`) não for `.githooks`, com a instrução dos ganchos; sair 1 se `--tem-lista` sair 2, com a instrução `git config --global prumo.termos <arquivo>`. A conferência roda só fora do CI, pelo sinal `GITHUB_ACTIONS`. Nada de `set -x` nem de imprimir a lista.
- prova: os itens do AC-1713
- verifica: for a in AC-1713; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1712 — O preparo lê a lista do segredo com máscara, o publicar confere o --commit antes do publish, e o testar.yml tem o preparo em cada perna [pendente]
- refs: AC-1714
- depende: T-1708
- motivo_depende: o `--commit "$GITHUB_SHA"` do publicar.yml e o `PRUMO_SO_PADROES=1` do fork são os modos que a T-1708 cria
- escreve: manutencao/preparar-lista-ci.sh, tests/preparar-lista-ci.test.sh, .github/workflows/testar.yml, .github/workflows/publicar.yml, tests/publicacao.test.sh
- possui: -
- le: -
- contexto: o D5 de `## Decisões`. O preparo `manutencao/preparar-lista-ci.sh` lê `PRUMO_TERMOS`; sem ele, ou sem `GITHUB_ACTIONS=true`, sai 1 com `preparar-lista-ci: segredo PRUMO_TERMOS ausente; sem a lista não se publica`; grava em `${RUNNER_TEMP:-${TMPDIR:-/tmp}}/prumo-termos` com `umask 077`; emite `::add-mask::<linha>` por `printf` para cada linha útil, antes de qualquer outra saída; sem `set -x`; roda `git config --global prumo.termos <arquivo>`; imprime só `preparar-lista-ci: lista pronta, N linhas`. O `publicar.yml`: preparo com `env: PRUMO_TERMOS: ${{ secrets.PRUMO_TERMOS }}` no passo, depois `sh manutencao/verificar-generico.sh --commit "$GITHUB_SHA"`, depois `sh testar.sh`, depois `npm stage publish`; nada de `PRUMO_SO_PADROES` nele. O `testar.yml`: cada perna roda o preparo antes do `sh testar.sh`; a perna de pull request de fork (`github.event.pull_request.head.repo.full_name != github.repository`) põe `PRUMO_SO_PADROES=1` no lugar. O `tests/publicacao.test.sh` troca a regra de `:130` por exatamente um `secrets.` (o `PRUMO_TERMOS`) no env do passo, e confere que nenhum workflow usa `pull_request_target`. O teste do preparo usa lista inventada, isola HOME, GIT_CONFIG_GLOBAL, GIT_CONFIG_NOSYSTEM e RUNNER_TEMP, e compara o sha256 de `git config --global --get prumo.termos` antes e depois, sem imprimir o valor.
- prova: os itens do AC-1714
- verifica: for a in AC-1714; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1713 — A documentação ganha a seção "Se um termo chegar ao GitHub", com oito passos e sem hash [pendente]
- refs: AC-1715
- depende: -
- escreve: docs/DOCUMENTACAO.md
- possui: -
- le: -
- contexto: a seção nova de `docs/DOCUMENTACAO.md`, com os oito passos do D6 de `## Decisões`, na ordem e com as palavras do dono. Sem hash, sem termo e sem nome de máquina. Ache o lugar pela seção de erro de montagem do próprio arquivo. O texto cita só "o incidente de 06-07/12/2026".
- prova: os itens do AC-1715
- verifica: for a in AC-1715; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1714 — As exceções atuais que casam termo viram o formato de hash, sem texto no arquivo [pendente]
- refs: AC-1719
- depende: T-1708
- motivo_depende: o arquivo novo só passa na trava que aceita o formato de hash, que é a da T-1708
- escreve: verificar-generico.permitidos
- possui: -
- le: -
- contexto: converter cada exceção de `verificar-generico.permitidos` (na raiz do kit) que casa termo da lista para `<glob>:termo-sha256:<hash>`, com o sha256 da linha da lista que ela casa. A conversão roda com um script descartável fora da árvore, que lê a lista pela configuração, não imprime o texto de nenhuma linha, e imprime só o número da linha do arquivo e o hash. As exceções que não casam termo ficam como estão. Nunca abrir nem imprimir o conteúdo da lista.
- prova: os itens do AC-1719
- verifica: for a in AC-1719; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -
```

## Comunicados

## Execução
