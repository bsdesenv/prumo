# Nenhum termo chega ao GitHub: a trava sem lista recusa, os ganchos viram obrigação da IA, a tag e a publicação conferem o histórico com a lista

> **Ordem do dono em 08/12/2026: este plano entra na frente da fila; o 071226-2 passa a vir depois dele.**
> **Emenda em 08/12/2026, pelo juízo de direção, decidida pelo dono: três bloqueios, as correções e as notas; ver `## Conferência`.**
> **Segunda emenda em 08/12/2026, pelo juízo, decidida pelo dono: a exceção de termo sai do repositório (lista privada, script de conversão), a tag confere só o corpo, o `gh api`, a lista protegida do Write e do Edit, as mutações dirigidas e o D6 com o que se aprendeu; ver `## Conferência`.**
> **Quarta emenda em 08/12/2026, três ajustes do dono: nada entre o script e a T-1708, todo `gh api graphql` recusado e a versão espera a lista; ver `## Conferência`.**
> **Terceira emenda em 08/12/2026, pelo juízo da terceira rodada, decidida pelo dono: a parada antes da T-1708 exige a decisão do dono sobre os termos do arquivo público e a origin em dia, o `gh api graphql`, só a chave `prumo.termos` vale, as cópias da lista, mutações como itens normais e a numeração do AC-1708; ver `## Conferência`.**
>
> 08/12/2026 · kit `prumo` · arquivo vivo · status: concluido · devs: 1 ·
> depois: 071226-cada-sinal-ensina-o-plano (formal no campo `depois:` do bloco `plano`; este plano vem depois do 071226, que está fechado) ·
> Nasce do incidente de 06-07/12/2026: um termo entrou num arquivo de teste e chegou ao GitHub. Este arquivo é público: não traz termo, hash de blob, hash de commit nem nome de máquina ligados ao incidente.

pode sair: sim — fase fechada em 09/12/2026, CI verde nas três pernas.

## Contexto

Um termo entrou num arquivo de teste e chegou ao GitHub. Saiu do arquivo no dia seguinte, mas a versão antiga ficou na história. A versão 1.5.0, montada no CI sem a lista, levou essa versão no histórico do pacote. Qualquer um dos buracos abaixo basta para o incidente se repetir. Estado de hoje, em `origin/desenv`:

1. Sem lista configurada, ou com caminho que não existe, a trava só avisa e sai 0: `manutencao/verificar-generico.sh:103-112`, `:317`, `:328`. O gerador do pacote repassa o aviso: `manutencao/gerar-historico.py:108-110`, `:117-118`.
2. Os ganchos versionados chamam a trava: `.githooks/pre-commit:9`, `.githooks/commit-msg:9`, `.githooks/pre-push:10,15`. Em tag, o pre-push só roda `verificar-versao.sh`: `.githooks/pre-push:19-22`. Os ganchos só ficam ligados onde rodou `manutencao/ligar-no-kit.py:159-172`, e só se `core.hooksPath` estiver vazio. Clone novo nasce sem eles.
3. O safety-net deixa passar commit e push (`pecas/claude/hooks/safety-net.sh:775-777`) e não olha `--no-verify`. O teste `pecas/opencode/plugins/safety-net.test.mjs:277-281` afirma que `git commit --no-verify` passa. Nenhuma peça da IA lê a lista.
4. O CI roda sem a lista, só a camada de padrões: `.github/workflows/testar.yml:52-66`. O `publicar.yml` não usa segredo (`:2`) e chega à trava só pelo prepack do `npm stage publish` (`:44-46`).
5. Os testes isolam a configuração e montam a própria lista: `tests/verificar-generico.test.sh:14`, `tests/gerar-historico.test.py:77-78`.
6. O `verificar-generico.permitidos`, público no GitHub desde 02/12/2026, traz termos nas exceções. O formato de hash que a primeira emenda propôs deixaria nele um hash sem chave de cada termo, conferível por dicionário.

A história do kit foi reescrita em 08/12/2026, e o incidente não existe mais nela. Este plano fecha os buracos para que ele não se repita, e o D6 é o procedimento para uma repetição.

## Fora de escopo

- A mesma guarda para os projetos que instalam o prumo (padrões de segredo e lista própria do projeto): D8, plano próprio se o dono quiser.
- Gravar o segredo, ligar a varredura do GitHub e configurar a lista em cada ambiente: passos do dono, na seção própria abaixo. Nenhuma tarefa deste plano faz isso.
- Reescrever a história do kit: já feita em 08/12/2026. O D6 é só o procedimento, escrito para uma repetição.
- Título e corpo de pull request, e notas de release: não passam pela trava neste plano. Ficam declarados como fora de escopo, e o juízo os tirou do D4.

## Decisões

**D1. Sem lista, recusa.** Na cópia do kit, a trava sai com erro no commit, no envio, na árvore e no gerador do pacote quando: a lista não está configurada; o caminho não existe; o arquivo é ilegível; ou a lista não tem nenhuma linha útil (só vazias ou comentários). Nesses casos sai 2 com a mensagem `verificar-generico: sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)`. Existe um único modo sem lista, que confere só os padrões: a variável `PRUMO_SO_PADROES=1`, e ela só vale com `GITHUB_ACTIONS=true` e `GITHUB_EVENT_NAME=pull_request`, que é o CI de pull request. Fora disso, `PRUMO_SO_PADROES=1` sai 2 com `verificar-generico: PRUMO_SO_PADROES só vale no CI de pull request`. No modo válido, a mensagem em stderr é `verificar-generico: modo só padrões (PRUMO_SO_PADROES=1); a lista não foi usada`, e a saída é 0. O gerador sem lista sai 1 e repassa a mensagem. Os testes seguem montando a própria lista; os de "sem lista" rodam com `env -u PRUMO_SO_PADROES`, e o de `PRUMO_SO_PADROES=1` fora do CI tira também `GITHUB_ACTIONS` e `GITHUB_EVENT_NAME` do ambiente.

Só a chave `prumo.termos` vale: o caminho padrão `${XDG_CONFIG_HOME:-$HOME/.config}/prumo/termos-proibidos` deixa de ser aceito, e o arquivo nele, sem a chave, sai 2 com a mensagem de falta.

A exceção de termo nunca fica no repositório. Ela vive na lista privada, em linhas `permitido:<glob>:<ERE>`, que a trava lê da lista e, no CI, do mesmo segredo; a linha `permitido:` não conta como termo, e a lista que só tem linhas assim sai 2 como a sem linha útil. As validações das exceções (ERE que casa a linha vazia, `.*` na ponta, ERE que não compila) valem para elas, e a mensagem diz só `linha N da lista`, sem a linha. O `verificar-generico.permitidos` público fica só com exceções de padrão e passa pela camada de termos: nenhum termo pode estar nele, e o formato `termo-sha256` não existe. A saída de um achado de termo é `arquivo:linha: termo da lista local: linha N da lista`, sem o texto casado, e mantém o `: ` depois do motivo, que o parser do gerador exige (`manutencao/gerar-historico.py:40`). A conversão das exceções atuais é o script versionado `manutencao/mover-excecoes-de-termo.sh`, que move as exceções de termo do arquivo público para a lista privada e imprime só contagens; rodá-lo na lista real é passo do dono, e a IA nunca edita a lista real.

**D2. Ganchos obrigatórios para a IA.** Numa cópia do kit, o safety-net (Claude e OpenCode) recusa, em `git commit` e `git push`:

- `git commit` e `git push` quando `core.hooksPath` não aponta para `.githooks`;
- `--no-verify` (inclusive por prefixo, `--no-veri…`), e o `n` dentro de grupo curto do commit (`-n`, `-an`, `-nm`);
- `-c`, `--config-env`, `GIT_CONFIG_*` (COUNT, KEY, VALUE, PARAMETERS), `GIT_DIR`, `--git-dir` e `--work-tree`;
- comando que define `PRUMO_SO_PADROES` ou grava `prumo.termos`;
- `gh api` com método de escrita em endpoints de contents ou de git, explícito (`-X` ou `--method` PUT, POST, PATCH ou DELETE) ou implícito (`-f`, `-F`, `--field`, `--raw-field`, `--input`; o método GET explícito libera, porque o `gh` passa os campos como consulta);
- todo `gh api graphql`, porque o kit não usa graphql, inclusive com `--input` e com `-F query=@arquivo`;
- Write e Edit (e o `apply_patch`) no arquivo da lista (o caminho resolvido de `prumo.termos`), em `~/.gitconfig` e em `~/.config/git/config`, numa sessão cuja pasta é cópia do kit, pelo bloqueio por caminho que já existe em `pecas/claude/hooks/safety-net.sh:632-639`.

A mensagem diz o comando que liga os ganchos (`git config core.hooksPath .githooks`). O diretório do comando é resolvido nas formas `git -C X`, `cd X && git`, `cd X; git`, `(cd X && git …)`, `pushd X` e `env -C X`. A cópia do kit se reconhece por `manutencao/verificar-generico.sh` na raiz do repositório, OU por `remote.origin.url` de bsdesenv/prumo. O que escapa fica escrito aqui, e não é tarefa do executor: alias do git, `sh -c`, `xargs`, `find -exec` e `$VAR` não expandida, como em `pecas/claude/hooks/safety-net.sh:731-741`. Fora da cópia do kit nada muda: o caso de `pecas/opencode/plugins/safety-net.test.mjs:280` (PONTE, fora do kit) segue passando com o mesmo resultado. O de `:281` roda na raiz do kit (RAIZ) e passa a ser recusado.

**D3. O portão local exige ganchos e lista.** `sh testar.sh` fora do CI (sem `GITHUB_ACTIONS`) sai 1 com a instrução se o `core.hooksPath` efetivo (lido com `git config --get`) não for `.githooks`, ou se a trava não tem lista. Para a lista, o `testar.sh` pergunta à própria trava com `sh manutencao/verificar-generico.sh --tem-lista`, que sai 0 ou 2 sem imprimir caminho nem conteúdo. No CI essa conferência não roda. Cobre quem roda o portão numa cópia sem ganchos (ver Riscos que ficam).

**D4. A tag confere a mensagem e a árvore.** Ao enviar tag `v*`, o pre-push roda `sh manutencao/verificar-generico.sh --commit "$local"` com a lista, passa só o corpo da mensagem da tag (`git for-each-ref --format='%(contents)' refs/tags/<tag>`) pelo modo `--mensagem`, e recusa a tag se a trava acusar. O `git cat-file tag` não serve: traz o cabeçalho `tagger`, com e-mail, que a regra de e-mail acusa, e toda tag real seria recusada. A conferência do pacote com o gerador não entra aqui: fica com o D5, que segura a publicação.

**D5. A publicação confere com a lista.** O `publicar.yml` e o `testar.yml` (este em push e em pull request do próprio repositório) leem a lista de um segredo do repositório, `PRUMO_TERMOS`. Antes de qualquer uso, o preparo `manutencao/preparar-lista-ci.sh` mascara cada linha com `::add-mask::`, emitido antes de qualquer outra saída, e só então rodam a trava completa. O segredo entra só no env do passo de preparo, nunca no do job. O `publicar.yml` roda o preparo, depois `sh manutencao/verificar-generico.sh --commit "$GITHUB_SHA"` com a lista, depois `sh testar.sh`, e o `npm stage publish` por último. Em cada perna do `testar.yml`, o preparo roda antes do `sh testar.sh`. O segredo é a lista inteira, com as linhas `permitido:`, e o preparo mascara também essas linhas. Pull request de fork (`github.event.pull_request.head.repo.full_name != github.repository`, junto de `github.event_name == 'pull_request'`, porque em push o `pull_request` é vazio e o `!=` seria verdadeiro) roda com `PRUMO_SO_PADROES=1` no lugar do preparo, e o `PRUMO_SO_PADROES` aparece só nesse passo. Sem o segredo, o preparo sai 1 e o `publicar.yml` não publica. O preparo também sai 1 se `GITHUB_ACTIONS` não for `true`. Nenhum workflow usa `pull_request_target`. Gravar o segredo é passo do dono.

**D6. Procedimento de vazamento.** `docs/DOCUMENTACAO.md` ganha a seção "Se um termo chegar ao GitHub", sem hash e sem termo, com estes passos:

1. parar lançamentos;
2. corrigir a ponta;
3. apagar as execuções do Actions que acusaram, porque o log guarda o achado;
4. reescrever a história com `git filter-repo` e conferir árvores e contagens antes e depois;
5. desligar o `publicar.yml` durante o push com `--force-with-lease` e religar depois;
6. sincronizar cada cópia: `git fetch origin --force --tags` (o fetch comum não troca tag que já existe, e a tag antiga segura a história velha), depois `reset`, `reflog expire`, `gc` e a conferência com `cat-file`;
7. pedir ao suporte do GitHub a purga, com os dados que o suporte pede (repositório, número de PRs afetados, primeiro commit mudado, LFS, tipo do dado);
8. lançar versão nova e despublicar a afetada dentro de 72 h. A despublicação só fica provada com `npm unpublish PACOTE@VERSÃO --loglevel=http` mostrando `PUT 200`, com `npm login` antes e `npm logout` depois: sem login, o npm responde 404, e o comando imprime sucesso mesmo assim.

O procedimento serve para uma repetição: a história foi reescrita em 08/12/2026.

**D7. Varredura de segredos do GitHub.** O dono liga, no repositório, a varredura de segredos e o bloqueio de envio com os padrões do GitHub, que são grátis em repositório público. Isso não cobre os termos da lista, mas cobre chaves e tokens. É passo do dono.

**D8. Fora deste plano:** a mesma guarda para os projetos que instalam o prumo (padrões de segredo e lista própria do projeto) vira plano próprio, se o dono quiser.

**Ordem de subida.** 1) A etapa 1 sobe no push, e a origin/desenv fica em dia com ela: nenhum commit pendente carrega o arquivo antigo no push da T-1708. 2) O dono decide sobre os termos do arquivo público (o pendente dos Passos do dono): (a) se forem sensíveis, roda o D6 antes, com a reescrita da história sem eles, e a T-1708 só sobe depois dela; (b) se não forem, registra no plano, sem citar os termos, por que não são sensíveis. Sem uma das duas, a T-1708 não sobe, porque o commit dela tira essas linhas do arquivo público, e o diff dele mostraria no GitHub quais eram termo. 3) O dono roda o script da T-1714 na lista real (a `parada` do bloco). Do script ao commit da T-1708 não entra commit nenhum: comunicado, emenda, nota da parada e o registro do (b) sobem antes do script ou entram num commit depois do da T-1708. Um commit nesse intervalo leva o arquivo antigo na árvore, e o pre-push com a trava nova recusa o envio. 4) Toda cópia da lista, em outro ambiente ou máquina, recebe as linhas `permitido:` (ou aponta a chave `prumo.termos` para o mesmo arquivo). 5) O dono grava o segredo `PRUMO_TERMOS` com a lista já com as linhas `permitido:`. 6) A T-1708 e a T-1712 sobem no mesmo push, só depois dos passos acima. O `verificar-generico.permitidos` limpo pelo script fica no working tree sem commit e sobe no commit da T-1708 (está no `escreve` dela): a trava nova, em modo árvore, recusa o arquivo público com termo.

**Decisões do dono de 08/12/2026, da primeira versão, que seguem valendo.** A variável do modo explícito é `PRUMO_SO_PADROES=1`; o script de preparo é `manutencao/preparar-lista-ci.sh` e lê `PRUMO_TERMOS`. Não há tarefa de juiz: fica só o painel que o validador deriva dos caminhos de trava. `limite` do bloco: 3. O `depois:` do 071226-2 passa a citar este plano, no bloco `plano` e na prosa do cabeçalho.

**Decisões do dono de 08/12/2026, da segunda emenda.** A exceção de termo vive só na lista privada, em `permitido:<glob>:<ERE>`; o script de conversão é `manutencao/mover-excecoes-de-termo.sh`, e o dono o roda na lista real. Na tag, só o corpo da mensagem passa pela trava. As mutações dos critérios da camada de termos são dirigidas, por `sed`.

## Riscos que ficam

- Pessoa ou ferramenta fora do Claude e do OpenCode, numa cópia sem os ganchos, só é pega pelo CI depois do envio. O D3 cobre quem roda o portão; o D1 só age quando o gancho roda.
- Os escapes do D2 (alias do git, `sh -c`, `xargs`, `find -exec`, `$VAR` não expandida) não são barrados pelo safety-net. Quem os usa cai no pre-commit e no pre-push, que olham o conteúdo, não o comando.
- O prefixo `HOME=` ou `XDG_CONFIG_HOME=` num comando do Bash aponta o git para outra configuração global, e o safety-net só protege o `~/.gitconfig`, o `~/.config/git/config` e o arquivo da lista resolvido.
- Uma lista falsa com uma linha útil, apontada por `prumo.termos`, passa pelo `--tem-lista` e pela trava: ela só acusa o que a linha casar. No CI, a lista é a do segredo.
- A escrita da lista pelo Bash (`>`, `tee`, `sed -i`, `cp`) não é barrada pelo safety-net, que protege só Write e Edit: a lista é do dono, e quem a altera por comando só é pego pela conferência dele.
- Exceção pública escrita com metacaractere que esconde um termo (o texto da exceção não casa o termo, mas a ERE dela casa o trecho) passa pela camada de termos do arquivo público e pelo script de conversão, que só pegam o que a lista casa no texto. Quem revisa o arquivo público é o dono.
- Entre o passo do dono (script rodado na lista real) e o commit da T-1708, a trava antiga barra qualquer commit, porque o arquivo público limpo deixa de isentar os arquivos que dependiam dele. Por isso a etapa 2 é só a T-1708.

## Passos do dono

Estes passos não são tarefas do executor. Quem executa o plano os lista ao dono e não os faz.

- Decidir sobre os termos do arquivo público, antes de a T-1708 subir (o pendente abaixo): (a) se forem sensíveis, rodar o D6 antes, com a reescrita da história sem eles, e só então subir a T-1708; (b) se não forem, registrar no plano, sem citar os termos, por que não são sensíveis. Sem uma das duas, a T-1708 não sobe.
- Depois da etapa 1 enviada, com a origin/desenv em dia (nenhum commit pendente com o arquivo antigo), e depois da decisão acima: rodar `sh manutencao/mover-excecoes-de-termo.sh` na raiz do kit, com a lista real configurada, e conferir as contagens que ele imprime. Não commitar o arquivo público limpo: ele sobe no commit da T-1708.
- Toda cópia da lista, em outro ambiente ou máquina, recebe as linhas `permitido:` (ou aponta a chave `prumo.termos` para o mesmo arquivo) antes de a T-1708 subir.
- Gravar o segredo `PRUMO_TERMOS` (D5), com `gh secret set PRUMO_TERMOS -R bsdesenv/prumo < <arquivo da lista>`, a lista já com as linhas `permitido:`. Só depois disso sobem a T-1708 e a T-1712.
- Ligar, no repositório, a varredura de segredos e o bloqueio de envio com os padrões do GitHub (D7).
- Em cada ambiente que trabalha no kit: configurar a lista com `git config --global prumo.termos <arquivo>` e rodar `python3 manutencao/ligar-no-kit.py`.

Decidido pelo dono em 08/12/2026: (b), os termos do verificar-generico.permitidos público não são sensíveis. As nove linhas que batem com a lista citam só o que já é público por natureza: o endereço do repositório e o do site, o nome do autor no crédito e no LICENSE, e um projeto público de terceiros citado nos estudos. O diff da T-1708 mostra que esses nomes estão na lista, e isso não expõe nada além do que já está publicado. O D6 não roda antes da T-1708.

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

Segunda emenda, juízo decidido pelo dono em 08/12/2026. Uma linha por item, todos acolhidos.

1. Acolhido: a exceção de termo nunca fica no repositório. O formato `termo-sha256` sai; a exceção vive na lista privada, em `permitido:<glob>:<ERE>`, lida da lista e, no CI, do mesmo segredo; o arquivo público passa pela camada de termos; a conversão vira o script `manutencao/mover-excecoes-de-termo.sh`, testado com listas inventadas, rodado pelo dono na lista real (D1, AC-1716, AC-1719, T-1714, T-1708).
2. Acolhido: a saída do achado de termo mantém o `: ` depois do motivo que o parser do gerador exige, e um item prova que o gerador a aceita (D1, AC-1709, AC-1717).
3. Acolhido: na tag, só o corpo passa pela trava, por `git for-each-ref`, e a tag com e-mail fora do domínio de exemplo no tagger é aceita (D4, AC-1711, T-1709).
4. Acolhido: o `gh api` com método de escrita em contents ou git é recusado, explícito ou implícito (D2, AC-1712, T-1710).
5. Acolhido: as mutações da camada de termos (texto omitido e exceção) são dirigidas, por `sed`, e nenhuma devolve a trava inteira a HEAD (AC-1716, AC-1717).
6. Acolhido: as mutações que restauram arquivo usam `git show HEAD:<arquivo> > <arquivo>`, e a seção diz o estado do índice em que os itens rodam (Critérios de aceite).
7. Acolhido: `tests/empacotamento.test.sh` e `tests/portas.test.sh` trazem a trava do working tree, e um item roda os quatro testes (AC-1709, T-1708).
8. Acolhido: o preparo ganha o item com `PRUMO_TERMOS=x` sem `GITHUB_ACTIONS`, a mutação da exigência de CI e a comparação do sha256 da configuração global feita no comando do critério (AC-1714, T-1712).
9. Acolhido: item do `testar.yml` com o preparo antes do `sh testar.sh` em todas as pernas, a condição de fork e o `PRUMO_SO_PADROES` só nela; item do script com os `::add-mask::` antes de qualquer outra saída (AC-1714).
10. Acolhido: o caso de `safety-net.test.mjs:281` roda na raiz do kit e passa a ser recusado; o de `:280` (PONTE) não muda (D2, AC-1712, T-1710).
11. Acolhido como pendente do dono: se os termos citados hoje no arquivo público acionam o procedimento de vazamento (Passos do dono).
12. Acolhido: o caso `PRUMO_SO_PADROES=1` fora do CI tira também `GITHUB_ACTIONS` e `GITHUB_EVENT_NAME` do ambiente, no critério e no contexto da tarefa (D1, AC-1708, T-1708).
13. Acolhido: o safety-net recusa Write e Edit no arquivo da lista, no `~/.gitconfig` e no `~/.config/git/config`; os prefixos `HOME=` e `XDG_CONFIG_HOME=` e a lista falsa com uma linha útil ficam em Riscos que ficam (D2, AC-1712, T-1710).
14. Acolhido: o texto diz que a história foi reescrita em 08/12/2026 e que o D6 serve para uma repetição (Contexto, Fora de escopo, D6).
15. Acolhido: o D6 ganha o `git fetch origin --force --tags` antes do `reflog expire` e do `gc`, e a despublicação provada por `PUT 200` com `npm login` antes e `npm logout` depois (D6, AC-1715, T-1713).
16. Acolhido: o status do 071226 passa a concluído, como nos planos fechados.

Terceira emenda, juízo da terceira rodada, decidida pelo dono em 08/12/2026. Uma linha por item, todos acolhidos.

1. S1, BLOQUEIA, acolhido: o commit da T-1708 tira do arquivo público as linhas de termo, e o diff dele mostraria no GitHub quais eram termo. A parada exige a decisão do dono sobre os termos (o item 11 da segunda emenda): (a) sensíveis, o D6 roda antes e a T-1708 só sobe depois; (b) não sensíveis, o dono registra no plano, sem citar os termos, por que não são. Sem uma das duas, a T-1708 não sobe (parada do bloco, Ordem de subida, Passos do dono).
2. S2, acolhido: a parada exige a origin/desenv em dia com a etapa 1 já enviada antes de o dono rodar o script, para que nenhum commit pendente carregue o arquivo antigo no push da T-1708.
3. S3, acolhido: os itens de mutação deixam de ter o prefixo `Mutação: `, e ficam como itens numerados normais, que o awk do verifica pega; a linha `resultado` diz que é mutação.
4. S4, acolhido: numa cópia do kit, o safety-net recusa também `gh api graphql` com mutação (o campo `query` começando por `mutation`, ou qualquer `createCommitOnBranch`), com caso de teste (D2, AC-1712, T-1710).
5. S5, acolhido: só a chave `prumo.termos` vale, e o caminho padrão da lista deixa de ser aceito, com o caso de teste do arquivo no caminho padrão sem a chave saindo 2 (D1, AC-1708, T-1708); a escrita da lista pelo Bash vai para Riscos que ficam.
6. S6, acolhido: toda cópia da lista, em outro ambiente ou máquina, recebe as linhas `permitido:` (ou aponta a chave para o mesmo arquivo) antes de a T-1708 subir (Passos do dono, Ordem de subida).
7. S7, acolhido: a exceção pública escrita com metacaractere que esconde um termo vai para Riscos que ficam.
8. S8, acolhido: um item confere a guarda `github.event_name == 'pull_request'` na condição de fork (AC-1714).
9. S9, acolhido: o AC-1708 foi renumerado, sem o item 11 repetido; os itens de todos os critérios foram renumerados em sequência.
10. Acolhido: a linha `pode sair` do 071226 passa a "sim — concluído em 08/12/2026", como nos planos fechados.

Quarta emenda, três ajustes decididos pelo dono em 08/12/2026. Uma linha por item.

1. C1, acolhido: do script ao commit da T-1708 não entra commit nenhum; comunicado, emenda, nota da parada e o registro do (b) sobem antes do script ou entram num commit depois do da T-1708, porque um commit nesse intervalo leva o arquivo antigo na árvore e o pre-push com a trava nova recusa o envio (parada do bloco, Ordem de subida).
2. C2, acolhido: numa cópia do kit, todo `gh api graphql` é recusado, porque o kit não usa graphql; isso substitui a regra da query com `mutation` (S4), e entram casos para `--input` e para `-F query=@arquivo` (D2, AC-1712, T-1710).
3. N1, decisão do dono: a linha do plano passa a "pode sair: não — a tag e a publicação só conferem com a lista depois da T-1709 e da T-1712"; nenhuma versão sai pelo caminho do incidente enquanto essas duas tarefas não estiverem feitas. O `frentes.sh pode-sair` confirma que o plano segura a versão.

## Critérios de aceite

Estado do índice: os itens rodam com os arquivos do `escreve` da tarefa no working tree e já adicionados ao índice (`git add`). A trava em modo árvore confere o índice, e o `git checkout -- arquivo` restauraria do índice, que já traz a mudança. A mutação que volta o arquivo a HEAD usa `git show HEAD:<arquivo> > <arquivo>`. As mutações da camada de termos (AC-1716 e AC-1717) são dirigidas, por `sed` sobre uma função da trava, porque devolver a trava inteira a HEAD falharia por outros casos e não provaria nada. Toda mutação guarda o arquivo da tarefa em `$d`, devolve-o ao fim e não toca o índice, e verifica que o teste falha. Cada mutação está como item numerado, para o verifica rodar.

#### AC-1708 — D1: sem lista, a trava recusa com a mensagem nova; o modo só padrões vale só no CI de pull request
- Então, sem `prumo.termos` e sem o arquivo padrão, a trava sai 2 com a mensagem de falta nos modos de árvore, de commit, de envio e de histórico
- E uma lista sem nenhuma linha útil (só vazias, só comentários ou só linhas `permitido:`) sai 2 com a mesma mensagem de falta
- E um caminho inexistente, ou um arquivo ilegível, sai 2 com a mesma mensagem de falta
- E o arquivo no caminho padrão `${XDG_CONFIG_HOME:-$HOME/.config}/prumo/termos-proibidos`, sem a chave `prumo.termos`, sai 2 com a mesma mensagem de falta, e a trava e o `docs/LEIA-ME.md` deixam de citar esse caminho
- E `PRUMO_SO_PADROES=1` fora do CI de pull request, sem `GITHUB_ACTIONS` nem `GITHUB_EVENT_NAME` no ambiente, sai 2 com `só vale no CI de pull request`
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
6. `t=$(mktemp -d) && printf 'permitido:*.md:xyz\n' > "$t/lista" && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: sem a lista de termos' "$t/err"`
   resultado: código 2 com uma lista que só tem linha `permitido:`, que não conta como termo.
7. `t=$(mktemp -d) && mkdir -p "$t/cfg/prumo" "$t/.config/prumo" && printf 'termo-de-teste\n' > "$t/cfg/prumo/termos-proibidos" && printf 'termo-de-teste\n' > "$t/.config/prumo/termos-proibidos" && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; a=$?; env -u PRUMO_SO_PADROES -u XDG_CONFIG_HOME GIT_CONFIG_GLOBAL=/dev/null HOME="$t" sh manutencao/verificar-generico.sh > /dev/null 2>> "$t/err"; b=$?; test $a -eq 2 && test $b -eq 2 && grep -qF 'verificar-generico: sem a lista de termos' "$t/err"`
   resultado: código 2 nas duas formas do caminho padrão (com `XDG_CONFIG_HOME` e com `$HOME/.config`), sem a chave `prumo.termos`.
8. `! grep -qF 'termos-proibidos' manutencao/verificar-generico.sh docs/LEIA-ME.md`
   resultado: código 0. Nem a trava nem o LEIA-ME citam o caminho padrão.
9. `t=$(mktemp -d) && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/nao-existe" HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: sem a lista de termos' "$t/err"`
   resultado: código 2 com o caminho da lista inexistente.
10. `t=$(mktemp -d) && printf 'x\n' > "$t/lista" && chmod 000 "$t/lista" && if [ "$(id -u)" -eq 0 ]; then exit 0; fi; env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: sem a lista de termos' "$t/err"`
   resultado: código 2 com o arquivo ilegível. Como root a permissão não se aplica, e o item passa sem rodar.
11. `t=$(mktemp -d) && env -u GITHUB_ACTIONS -u GITHUB_EVENT_NAME PRUMO_SO_PADROES=1 GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'verificar-generico: PRUMO_SO_PADROES só vale no CI de pull request' "$t/err"`
   resultado: código 2 com `PRUMO_SO_PADROES=1` fora do CI.
12. `t=$(mktemp -d) && env GITHUB_ACTIONS=true GITHUB_EVENT_NAME=push PRUMO_SO_PADROES=1 GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 2 && grep -qF 'só vale no CI de pull request' "$t/err"`
   resultado: código 2 com `PRUMO_SO_PADROES=1` no CI de push, que não é pull request.
13. `t=$(mktemp -d) && env GITHUB_ACTIONS=true GITHUB_EVENT_NAME=pull_request PRUMO_SO_PADROES=1 GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh > /dev/null 2> "$t/err"; test $? -eq 0 && grep -qF 'verificar-generico: modo só padrões (PRUMO_SO_PADROES=1); a lista não foi usada' "$t/err"`
   resultado: código 0 e a mensagem do modo válido no stderr. A variável é posta de propósito neste item.
14. `d=$(mktemp -d) && cp manutencao/verificar-generico.sh "$d/" && git show HEAD:manutencao/verificar-generico.sh > manutencao/verificar-generico.sh && { sh tests/verificar-generico.test.sh > /dev/null 2>&1; r=$?; cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; test $r -ne 0; }`
   resultado: mutação; código 0. Com a mudança desfeita, o teste falha, e o arquivo volta ao estado da tarefa. Roda com a mudança da tarefa no índice, que não é tocado.

#### AC-1709 — D1: o gerador do pacote sem lista sai 1 e repassa a mensagem, aceita o achado de termo no formato novo, e os testes de empacotamento, portas e atualização trazem a trava do working tree
- Então `manutencao/gerar-historico.py` sai 1 e repassa a mensagem de falta sem lista; com lista e um objeto plantado com termo sai 1 com o achado; sem termo sai 0
- E o achado de termo no modo histórico, `origem@hash:linha: termo da lista local: linha N da lista`, casa o `ACHADO` do gerador (`manutencao/gerar-historico.py:40`), com o motivo `termo da lista local`
- E `tests/empacotamento.test.sh` e `tests/portas.test.sh` trazem a trava do working tree (`manutencao/verificar-generico.sh`) para o kit temporário, como já trazem o gerador, e os quatro testes que dependem dela (esses dois, `tests/atualizar.test.py` e `tests/atualizar-caracterizacao.test.py`) passam com lista inventada na configuração isolada
- E o teste roda o gerador de verdade, com a trava de verdade, na configuração isolada

Verificação:
1. `env -u PRUMO_SO_PADROES python3 tests/gerar-historico.test.py > /dev/null`
   resultado: código 0. O teste de integração cobre os três casos.
2. `grep -qF 'sem a lista de termos' tests/gerar-historico.test.py && grep -qF 'GIT_CONFIG_GLOBAL' tests/gerar-historico.test.py && grep -qF 'termo da lista local: linha' tests/gerar-historico.test.py`
   resultado: código 0. O teste confere a mensagem repassada, isola a configuração global e confere o formato novo do achado.
3. `python3 -c "import importlib.util as u; s = u.spec_from_file_location('gh', 'manutencao/gerar-historico.py'); m = u.module_from_spec(s); s.loader.exec_module(m); x = m.ACHADO.match('pasta/arquivo.md@' + 'a' * 40 + ':3: termo da lista local: linha 2 da lista'); assert x and x.group('motivo') == 'termo da lista local' and x.group('origem') == 'pasta/arquivo.md'"`
   resultado: código 0. O parser do gerador aceita o achado de termo no formato novo, com o `: ` depois do motivo. O hash é inventado.
4. `grep -qF 'manutencao/verificar-generico.sh' tests/portas.test.sh && grep -qF 'verificar-generico.sh' tests/empacotamento.test.sh`
   resultado: código 0. Os dois testes trazem a trava do working tree.
5. `env -u PRUMO_SO_PADROES sh tests/empacotamento.test.sh > /dev/null && env -u PRUMO_SO_PADROES sh tests/portas.test.sh > /dev/null && env -u PRUMO_SO_PADROES python3 tests/atualizar.test.py > /dev/null && env -u PRUMO_SO_PADROES python3 tests/atualizar-caracterizacao.test.py > /dev/null`
   resultado: código 0. Os quatro testes passam com a trava nova.

#### AC-1710 — D4: numa sequência de commits em que o termo entra e sai antes do envio, o push é recusado
- Então o `.githooks/pre-push` recusa o envio quando algum commit que sobe tem termo, mesmo que um commit seguinte o tire, e o remoto bare fica sem a ref
- E o teste prova isso com repositório temporário e remoto bare, com HOME isolado e a lista montada no próprio repositório temporário
- E a mutação (a faixa do pre-push trocada por `--commit "$local"`) faz o caso "entra e sai" falhar

Verificação:
1. `sh tests/pre-push.test.sh > /dev/null`
   resultado: código 0. O teste cria o repositório temporário e o remoto bare, faz os commits com o termo entrando e saindo, tenta o push e confere a recusa.
2. `grep -qF 'bare' tests/pre-push.test.sh`
   resultado: código 0. O teste usa remoto bare.
3. `d=$(mktemp -d) && cp .githooks/pre-push "$d/" && sed 's/--commits "\$local" --not --remotes="\$1"/--commit "$local"/' "$d/pre-push" > .githooks/pre-push; m=$(grep -c -F -- '--commit "$local"' .githooks/pre-push); if [ "$m" -ge 1 ]; then sh tests/pre-push.test.sh > /dev/null 2>&1; r=$?; else r=0; fi; cp "$d/pre-push" .githooks/pre-push; test "$m" -ge 1 && test "$r" -ne 0`
   resultado: mutação; código 0. A troca de faixa por `--commit` aconteceu, e o caso "entra e sai" falha. Se a troca não achar a chamada da faixa, o item sai 1, e o executor ajusta o padrão do sed. Roda com a mudança da tarefa no índice, que não é tocado.

#### AC-1711 — D4: o push de tag `v*` confere a árvore com `--commit` e a mensagem da tag com `--mensagem`
- Então o pre-push, ao subir `refs/tags/v*`, roda `--commit "$local"` com a lista e passa a mensagem da tag anotada pelo `--mensagem`, e recusa a tag se a trava acusar
- E o teste tem o caso de tag com termo na mensagem (recusada), o de tag com versão que tem termo na árvore (recusada) e o de tag limpa (aceita)
- E só o corpo da mensagem da tag passa pela trava, lido por `git for-each-ref --format='%(contents)' refs/tags/<tag>`; o `git cat-file tag`, que traz o cabeçalho `tagger` com e-mail, não é usado, e a tag com e-mail fora do domínio de exemplo no tagger é aceita (o e-mail se monta por partes no teste, porque o arquivo passa pela trava)
- E a mutação (a linha do `--mensagem` tirada do pre-push) faz o teste falhar
- E a mutação (o `for-each-ref` trocado por `cat-file tag`) faz o caso do tagger falhar

Verificação:
1. `sh tests/pre-push.test.sh > /dev/null`
   resultado: código 0. Os três casos de tag estão no teste.
2. `grep -qF -- '--mensagem' .githooks/pre-push && grep -qF -- '--commit' .githooks/pre-push && grep -qF 'for-each-ref' .githooks/pre-push && ! grep -qF 'cat-file tag' .githooks/pre-push`
   resultado: código 0. O pre-push usa os dois modos e lê o corpo da tag por `for-each-ref`, sem `cat-file tag`.
3. `grep -qF 'tagger' tests/pre-push.test.sh`
   resultado: código 0. O teste tem o caso da tag com e-mail no tagger, aceita.
4. `d=$(mktemp -d) && cp .githooks/pre-push "$d/" && grep -v -F -- '--mensagem' "$d/pre-push" > .githooks/pre-push; sh tests/pre-push.test.sh > /dev/null 2>&1; r=$?; cp "$d/pre-push" .githooks/pre-push; test $r -ne 0`
   resultado: mutação; código 0. Sem a linha do `--mensagem`, o teste falha, e o arquivo volta. Roda com a mudança da tarefa no índice, que não é tocado.
5. `d=$(mktemp -d) && cp .githooks/pre-push "$d/" && sed "s/git for-each-ref --format='%(contents)' [^ ]*/git cat-file tag \"\$local\"/" "$d/pre-push" > .githooks/pre-push; m=$(grep -c -F 'cat-file tag' .githooks/pre-push); if [ "$m" -ge 1 ]; then sh tests/pre-push.test.sh > /dev/null 2>&1; r=$?; else r=0; fi; cp "$d/pre-push" .githooks/pre-push; test "$m" -ge 1 && test "$r" -ne 0`
   resultado: mutação; código 0. Com o `cat-file tag` no lugar, o caso do tagger com e-mail falha. Se a troca não achar o `for-each-ref`, o item sai 1, e o executor ajusta o padrão do sed. Roda com a mudança da tarefa no índice, que não é tocado.

#### AC-1712 — D2: nos safety-nets, numa cópia do kit, os comandos das formas listadas são recusados; fora da cópia, nada muda
- Então, numa cópia do kit sem `core.hooksPath=.githooks`, o safety-net recusa `git commit` e `git push`, e também `--no-verify` (inclusive por prefixo), `-n`, `-an` e `-nm`
- E recusa `-c`, `--config-env`, `GIT_CONFIG_*`, `GIT_DIR`, `--git-dir`, `--work-tree`, o comando que define `PRUMO_SO_PADROES` ou grava `prumo.termos`, e `gh api` com método de escrita em contents ou git, explícito (`-X`, `--method`) ou implícito (`-f`, `-F`, `--field`, `--raw-field`, `--input`)
- E recusa todo `gh api graphql`, porque o kit não usa graphql, inclusive com `--input` e com `-F query=@arquivo`
- E, numa cópia do kit, recusa Write e Edit no arquivo da lista (o caminho resolvido de `prumo.termos`), em `~/.gitconfig` e em `~/.config/git/config`, pelo bloqueio por caminho de `safety-net.sh:632-639`
- E resolve o diretório em `git -C X`, `cd X && git`, `cd X; git`, `(cd X && git …)`, `pushd X` e `env -C X`, e reconhece a cópia do kit por `manutencao/verificar-generico.sh` ou por `remote.origin.url` de bsdesenv/prumo
- E fora da cópia do kit nada muda: o caso de `safety-net.test.mjs:280` (PONTE) segue passando com o mesmo resultado; o de `:281` roda na raiz do kit (RAIZ) e passa a ser recusado; e todos os casos de cópia rodam em cópias temporárias, sem depender da raiz real
- E a mutação do safety-net sh faz o teste dele falhar

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh > /dev/null`
   resultado: código 0. Os casos de cópia do kit em pasta temporária passam.
2. `node pecas/opencode/plugins/safety-net.test.mjs > /dev/null`
   resultado: código 0. Integração pelo plugin: o js só repassa ao sh, o caso de :280 segue passando fora da cópia do kit, e o de :281, na raiz do kit, é recusado.
3. `grep -qF -- '--no-veri' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'GIT_CONFIG_' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'PRUMO_SO_PADROES' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'prumo.termos' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'gh api' pecas/claude/hooks/safety-net.test.sh && grep -qF -- '-an' pecas/claude/hooks/safety-net.test.sh && grep -qF -- '--raw-field' pecas/claude/hooks/safety-net.test.sh && grep -qF -- '--input' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'graphql' pecas/claude/hooks/safety-net.test.sh`
   resultado: código 0. Os casos das famílias de bloqueio estão no teste.
4. `grep -qF -- 'pushd' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'env -C' pecas/claude/hooks/safety-net.test.sh && grep -qF -- 'remote.origin.url' pecas/claude/hooks/safety-net.test.sh`
   resultado: código 0. Os casos de resolução do diretório e de reconhecimento da cópia estão no teste.
5. `grep -qF -- '.gitconfig' pecas/claude/hooks/safety-net.test.sh && grep -qF -- '.config/git/config' pecas/claude/hooks/safety-net.test.sh && grep -qF 'conferir("BLOQUEIA", [{ tool: "bash" }, { args: { command: "git commit --no-verify -m fixture" } }]' pecas/opencode/plugins/safety-net.test.mjs && grep -qF 'ponteSemBarrar("bash", { command: "git commit --no-verify -m fixture" }, 0, "opencode-no-verify-passa")' pecas/opencode/plugins/safety-net.test.mjs`
   resultado: código 0. Os casos de Write e Edit na lista e na configuração global estão no teste do sh; no do plugin, o caso de :281 é recusado na raiz do kit, e o de :280 segue como estava.
6. `grep -qF 'gh api graphql' pecas/claude/hooks/safety-net.test.sh && grep -qF -- '--input' pecas/claude/hooks/safety-net.test.sh && grep -qF 'query=@' pecas/claude/hooks/safety-net.test.sh`
   resultado: código 0. O teste tem os casos de `gh api graphql` recusado: o simples, o com `--input` e o com `-F query=@arquivo`.
7. `d=$(mktemp -d) && cp pecas/claude/hooks/safety-net.sh "$d/" && git show HEAD:pecas/claude/hooks/safety-net.sh > pecas/claude/hooks/safety-net.sh && { sh pecas/claude/hooks/safety-net.test.sh > /dev/null 2>&1; r=$?; cp "$d/safety-net.sh" pecas/claude/hooks/safety-net.sh; test $r -ne 0; }`
   resultado: mutação; código 0. Com a mudança desfeita, o teste do sh falha. Roda com a mudança da tarefa no índice, que não é tocado.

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
6. `d=$(mktemp -d) && cp testar.sh "$d/" && git show HEAD:testar.sh > testar.sh && t=$(mktemp -d) && { env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/nada sh testar.sh > "$t/out" 2>&1; r=$?; cp "$d/testar.sh" testar.sh; test $r -ne 1 || ! grep -qF 'core.hooksPath' "$t/out"; }`
   resultado: mutação; código 0. Com a mudança desfeita, a primeira verificação deixa de sair 1 com a instrução. A versão sem a conferência roda a suíte, por isso a execução é longa. Roda com a mudança da tarefa no índice, que não é tocado.

#### AC-1714 — D5: o preparo nunca imprime uma linha da lista, sai 1 sem o segredo ou sem o CI, e o publicar e o testar o chamam na ordem certa
- Então `manutencao/preparar-lista-ci.sh` sai 1 com a mensagem do dono sem `PRUMO_TERMOS` ou sem `GITHUB_ACTIONS=true`, inclusive com `PRUMO_TERMOS=x` posto e sem o CI
- E o teste com lista inventada confere que, fora das linhas `::add-mask::`, stdout e stderr não trazem linha da lista
- E toda linha `::add-mask::` vem antes de qualquer outra saída, e o script não tem `set -x`
- E o `publicar.yml` roda o preparo, depois `--commit "$GITHUB_SHA"`, depois `sh testar.sh`, e só então o `npm stage publish`; o `secrets.PRUMO_TERMOS` aparece uma vez, no env do passo de preparo, e nenhum `PRUMO_SO_PADROES` aparece nele
- E o preparo vem antes do `sh testar.sh` no `testar.yml` em todas as pernas (o passo não tem `matrix`), a condição de fork é `github.event.pull_request.head.repo.full_name != github.repository`, e o `PRUMO_SO_PADROES` aparece só no passo dela
- E a condição de fork traz a guarda `github.event_name == 'pull_request'` no mesmo passo
- E o teste isola HOME, GIT_CONFIG_GLOBAL, GIT_CONFIG_NOSYSTEM e RUNNER_TEMP, e o comando do critério, fora do arquivo de teste e no ambiente real, confere pelo sha256 que a configuração global não mudou, sem imprimir o valor
- E a mutação (um `set -x` injetado no script) faz o teste falhar
- E a mutação (a exigência de CI tirada, por `grep -v` da única linha que cita `GITHUB_ACTIONS`) faz o teste falhar

Verificação:
1. `t=$(mktemp -d) && env -u GITHUB_ACTIONS -u PRUMO_TERMOS HOME="$t" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 RUNNER_TEMP="$t" sh manutencao/preparar-lista-ci.sh > /dev/null 2> "$t/err"; test $? -eq 1 && grep -qF 'sem a lista não se publica' "$t/err"`
   resultado: código 0. O preparo sai 1 sem o segredo e sem o CI.
2. `t=$(mktemp -d) && env -u GITHUB_ACTIONS PRUMO_TERMOS=x HOME="$t" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 RUNNER_TEMP="$t" sh manutencao/preparar-lista-ci.sh > /dev/null 2> "$t/err"; test $? -eq 1 && grep -qF 'preparar-lista-ci:' "$t/err"`
   resultado: código 0. Com o segredo posto e sem `GITHUB_ACTIONS`, o preparo sai 1.
3. `sh tests/preparar-lista-ci.test.sh > /dev/null`
   resultado: código 0. O teste usa uma lista inventada de três linhas e confere que, fora das linhas `::add-mask::`, stdout e stderr não trazem nenhuma delas, e que a configuração global isolada não mudou pelo sha256.
4. `h() { git config --global --get prumo.termos 2> /dev/null | { sha256sum 2> /dev/null || shasum -a 256; }; }; a=$(h); sh tests/preparar-lista-ci.test.sh > /dev/null 2>&1; r=$?; b=$(h); test "$r" -eq 0 && test "$a" = "$b"`
   resultado: código 0. O sha256 de `git config --global --get prumo.termos` é o mesmo antes e depois do teste, no ambiente real, e o valor não é impresso.
5. `t=$(mktemp -d) && printf 'alfa-inventado\nbeta-inventado\npermitido:*.md:gama-inventado\n' > "$t/l" && env GITHUB_ACTIONS=true PRUMO_TERMOS="$(cat "$t/l")" HOME="$t" GIT_CONFIG_GLOBAL="$t/gc" GIT_CONFIG_NOSYSTEM=1 RUNNER_TEMP="$t" sh manutencao/preparar-lista-ci.sh > "$t/out" 2>&1; test $? -eq 0 && awk '/^::add-mask::/ { if (outra) exit 1; n++; next } { outra = 1 } END { exit n != 3 }' "$t/out"`
   resultado: código 0. As três linhas da lista, a `permitido:` inclusive, saem como `::add-mask::` antes de qualquer outra saída.
6. `! grep -n 'set -x' manutencao/preparar-lista-ci.sh`
   resultado: código 0, sem nenhuma linha achada.
7. `a=$(grep -n 'preparar-lista-ci' .github/workflows/publicar.yml | head -1 | cut -d: -f1) && c=$(grep -n -F -- '--commit "$GITHUB_SHA"' .github/workflows/publicar.yml | head -1 | cut -d: -f1) && t=$(grep -n 'sh testar.sh' .github/workflows/publicar.yml | head -1 | cut -d: -f1) && p=$(grep -n 'npm stage publish' .github/workflows/publicar.yml | head -1 | cut -d: -f1) && test -n "$a" && test -n "$c" && test -n "$t" && test -n "$p" && test "$a" -lt "$c" && test "$c" -lt "$t" && test "$t" -lt "$p"`
   resultado: código 0. A ordem é preparo, `--commit`, `testar.sh`, publish.
8. `test "$(grep -c 'secrets.PRUMO_TERMOS' .github/workflows/publicar.yml)" -eq 1 && ! grep -q 'PRUMO_SO_PADROES' .github/workflows/publicar.yml`
   resultado: código 0. O segredo aparece uma vez, e o publicar não tem o modo de fork.
9. `awk '/^      - / { b++ } b > 0 && /preparar-lista-ci/ && !p { p = b } b > 0 && /sh testar\.sh/ && !t { t = b } b > 0 && /matrix\./ { m[b] = 1 } END { exit !(p && t && p < t && !m[p]) }' .github/workflows/testar.yml`
   resultado: código 0. O passo do preparo vem antes do passo do `sh testar.sh` no `testar.yml` e não cita `matrix`, então vale para todas as pernas.
10. `grep -qF 'github.event.pull_request.head.repo.full_name != github.repository' .github/workflows/testar.yml`
   resultado: código 0. A condição de fork é a do texto.
11. `awk '/^      - / { b++ } { blk[b] = blk[b] "\n" $0 } END { for (i in blk) if (blk[i] ~ /head\.repo\.full_name != github\.repository/) { n++; if (blk[i] !~ /github\.event_name == .pull_request./) exit 1 } exit n < 1 }' .github/workflows/testar.yml`
   resultado: código 0. O passo da condição de fork traz também a guarda do evento `pull_request`.
12. `awk '/^      - / { b++ } { blk[b] = blk[b] "\n" $0 } END { for (i in blk) if (blk[i] ~ /PRUMO_SO_PADROES/) { n++; if (blk[i] !~ /head\.repo\.full_name != github\.repository/) exit 1 } exit n != 1 }' .github/workflows/testar.yml`
   resultado: código 0. O `PRUMO_SO_PADROES` aparece em um só passo do `testar.yml`, e é o da condição de fork.
13. `sh tests/publicacao.test.sh > /dev/null`
   resultado: código 0. O teste confere a regra nova do `secrets.` e a ausência de `pull_request_target` em todo workflow.
14. `d=$(mktemp -d) && cp manutencao/preparar-lista-ci.sh "$d/" && { printf 'set -x\n' | cat - "$d/preparar-lista-ci.sh" > manutencao/preparar-lista-ci.sh; sh tests/preparar-lista-ci.test.sh > /dev/null 2>&1; r=$?; cp "$d/preparar-lista-ci.sh" manutencao/preparar-lista-ci.sh; test $r -ne 0; }`
   resultado: mutação; código 0. Com o `set -x` injetado, o teste falha. Roda com a mudança da tarefa no índice, que não é tocado.
15. `d=$(mktemp -d) && cp manutencao/preparar-lista-ci.sh "$d/" && test "$(grep -c 'GITHUB_ACTIONS' "$d/preparar-lista-ci.sh")" -eq 1 && grep -v 'GITHUB_ACTIONS' "$d/preparar-lista-ci.sh" > manutencao/preparar-lista-ci.sh && { sh -n manutencao/preparar-lista-ci.sh || { cp "$d/preparar-lista-ci.sh" manutencao/preparar-lista-ci.sh; exit 1; }; sh tests/preparar-lista-ci.test.sh > /dev/null 2>&1; r=$?; cp "$d/preparar-lista-ci.sh" manutencao/preparar-lista-ci.sh; test $r -ne 0; }`
   resultado: mutação; código 0. Sem a exigência de CI, o teste falha. O item sai 1 sem mexer no arquivo se o script não tiver exatamente uma linha que cite `GITHUB_ACTIONS`. Roda com a mudança da tarefa no índice, que não é tocado.

#### AC-1715 — D6: a seção "Se um termo chegar ao GitHub" existe no arquivo em disco, com os oito passos, sem hash, e a trava passa nela
- Então `docs/DOCUMENTACAO.md`, no arquivo em disco, tem a seção com os oito passos do D6, na ordem
- E a seção não tem nenhum hash de 40 caracteres hexadecimais
- E o passo 6 traz `git fetch origin --force --tags` antes do `reflog expire` e do `gc`, e o passo 8 pede `npm login` antes, `npm logout` depois e a prova `PUT 200` da despublicação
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
   resultado: código 0 no ambiente de desenvolvimento, com a lista configurada e o `docs/DOCUMENTACAO.md` no índice. A trava confere a árvore inteira, incluindo a seção nova.
5. `s=$(awk '/^## Se um termo chegar ao GitHub$/ {p = 1; next} /^## / {p = 0} p' docs/DOCUMENTACAO.md) && printf '%s\n' "$s" | grep -E '^6\. ' | grep -qE 'fetch origin --force --tags.*reflog expire.*gc'`
   resultado: código 0. O passo 6 manda o `git fetch origin --force --tags` antes do `reflog expire` e do `gc`.
6. `s=$(awk '/^## Se um termo chegar ao GitHub$/ {p = 1; next} /^## / {p = 0} p' docs/DOCUMENTACAO.md) && printf '%s\n' "$s" | grep -qF 'PUT 200' && printf '%s\n' "$s" | grep -qF 'npm login' && printf '%s\n' "$s" | grep -qF 'npm logout' && printf '%s\n' "$s" | grep -qF 'loglevel=http'`
   resultado: código 0. O passo 8 traz o login, o logout e a prova `PUT 200`.
7. `d=$(mktemp -d) && cp docs/DOCUMENTACAO.md "$d/" && git show HEAD:docs/DOCUMENTACAO.md > docs/DOCUMENTACAO.md && { grep -qx '## Se um termo chegar ao GitHub' docs/DOCUMENTACAO.md; r=$?; cp "$d/DOCUMENTACAO.md" docs/DOCUMENTACAO.md; test $r -ne 0; }`
   resultado: mutação; código 0. Sem a seção, a primeira verificação falha. Roda com a mudança da tarefa no índice, que não é tocado.

#### AC-1716 — D1 e a camada de termos: a exceção de termo vive só na lista privada, em linhas `permitido:<glob>:<ERE>`, e o arquivo público não pode ter termo
- Então a trava lê as linhas `permitido:<glob>:<ERE>` da lista e aplica a exceção ao achado de termo do arquivo que casa o glob, com a mesma regra do trecho do `verificar-generico.permitidos`; no CI, a lista é a do segredo, e as linhas vêm dele
- E o `verificar-generico.permitidos` passa pela camada de termos: uma exceção com termo nele é achado, e o formato `termo-sha256` não existe mais
- E a linha `permitido:` com ERE que casa a linha vazia, com `.*` na ponta ou que não compila sai 2, e a mensagem diz só `linha N da lista`, sem a linha
- E o teste usa o `manutencao/mover-excecoes-de-termo.sh` (T-1714) para mover uma exceção inventada e confere que a trava a honra
- E a mutação dirigida (a leitura das linhas `permitido:` desligada, por `sed` na função `permitidos_da_lista`) faz o teste falhar

Verificação:
1. `sh tests/verificar-generico.test.sh > /dev/null`
   resultado: código 0. O teste tem os casos: a exceção da lista aceita, a mesma sem a linha acusada, a exceção com termo no arquivo público acusada, as três ERE inválidas saindo 2 sem imprimir a linha, e a conversão pelo script seguida da trava.
2. `grep -qF 'permitido:' tests/verificar-generico.test.sh && ! grep -qF 'termo-sha256' tests/verificar-generico.test.sh manutencao/verificar-generico.sh`
   resultado: código 0. O teste usa o formato `permitido:`, e o formato de hash não existe no teste nem na trava.
3. `sh manutencao/verificar-generico.sh > /dev/null 2>&1`
   resultado: código 0 no ambiente de desenvolvimento, com a lista real configurada, as linhas `permitido:` que o dono moveu para ela e o `verificar-generico.permitidos` limpo no índice. Prova que o arquivo público não tem termo.
4. `grep -qF 'mover-excecoes-de-termo.sh' tests/verificar-generico.test.sh`
   resultado: código 0. O teste move a exceção inventada pelo script da T-1714 e confere que a trava a honra.
5. `d=$(mktemp -d) && cp manutencao/verificar-generico.sh "$d/" && test "$(grep -c '^permitidos_da_lista() {$' "$d/verificar-generico.sh")" -eq 1 && sed 's/^permitidos_da_lista() {$/permitidos_da_lista() { return 0/' "$d/verificar-generico.sh" > manutencao/verificar-generico.sh && { sh -n manutencao/verificar-generico.sh || { cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; exit 1; }; sh tests/verificar-generico.test.sh > /dev/null 2>&1; r=$?; cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; test $r -ne 0; }`
   resultado: mutação; código 0. Sem a leitura das linhas `permitido:`, o caso da exceção na lista falha. O item sai 1 sem mexer no arquivo se a trava não tiver a função `permitidos_da_lista` em linha própria, e o executor ajusta o nome. Roda com a mudança da tarefa no índice, que não é tocado.

#### AC-1717 — D1 e a camada de termos: a trava nunca imprime o texto casado, e o achado de termo mantém o `: ` que o gerador exige
- Então a saída de um achado de termo da lista é `arquivo:linha: termo da lista local: linha N da lista`, sem o texto casado, em ambiente nenhum; o `: ` depois do motivo fica, porque o parser do gerador o exige (`manutencao/gerar-historico.py:40`)
- E o teste usa uma ERE e uma variação de caixa do termo de teste, e confere que a saída não contém o texto casado
- E a mutação dirigida (a função `saida_do_achado`, que monta a linha do achado, devolvendo o texto casado, por `sed`) faz o teste falhar

Verificação:
1. `sh tests/verificar-generico.test.sh > /dev/null`
   resultado: código 0. O teste confere a saída com a ERE e com a caixa trocada.
2. `grep -qF 'termo da lista local: linha' tests/verificar-generico.test.sh`
   resultado: código 0. O teste confere a forma da saída, com o `: ` depois do motivo.
3. `d=$(mktemp -d) && cp manutencao/verificar-generico.sh "$d/" && test "$(grep -c '^saida_do_achado() {$' "$d/verificar-generico.sh")" -eq 1 && sed 's/^saida_do_achado() {$/saida_do_achado() { echo "$4"; return 0/' "$d/verificar-generico.sh" > manutencao/verificar-generico.sh && { sh -n manutencao/verificar-generico.sh || { cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; exit 1; }; sh tests/verificar-generico.test.sh > /dev/null 2>&1; r=$?; cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; test $r -ne 0; }`
   resultado: mutação; código 0. Com a função devolvendo o texto casado (o quarto argumento), o teste falha. O item sai 1 sem mexer no arquivo se a trava não tiver a função `saida_do_achado` em linha própria, e o executor ajusta o nome. Roda com a mudança da tarefa no índice, que não é tocado.

#### AC-1718 — D3: o modo `--tem-lista` diz se há lista, sem imprimir caminho nem conteúdo
- Então `sh manutencao/verificar-generico.sh --tem-lista` sai 0 com lista usável e 2 sem, e em nenhum dos dois casos imprime caminho nem conteúdo
- E a mutação (o modo `--tem-lista` desfeito) faz o item de lista usável deixar de sair 0

Verificação:
1. `t=$(mktemp -d) && printf 'termo-de-teste\n' > "$t/lista" && env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" sh manutencao/verificar-generico.sh --tem-lista > "$t/out" 2>&1; test $? -eq 0 && test ! -s "$t/out"`
   resultado: código 0 e saída vazia, com lista usável.
2. `t=$(mktemp -d) && env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/verificar-generico.sh --tem-lista > "$t/out" 2>&1; test $? -eq 2 && test ! -s "$t/out"`
   resultado: código 2 e saída vazia, sem lista.
3. `d=$(mktemp -d) && cp manutencao/verificar-generico.sh "$d/" && git show HEAD:manutencao/verificar-generico.sh > manutencao/verificar-generico.sh && t=$(mktemp -d) && printf 'termo-de-teste\n' > "$t/lista" && { env -u GITHUB_ACTIONS GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" sh manutencao/verificar-generico.sh --tem-lista > /dev/null 2>&1; r=$?; cp "$d/verificar-generico.sh" manutencao/verificar-generico.sh; test $r -ne 0; }`
   resultado: mutação; código 0. Com a versão de HEAD, o modo não existe e o item de lista usável não sai 0. Roda com a mudança da tarefa no índice, que não é tocado.

#### AC-1719 — a conversão: o script versionado move as exceções de termo do arquivo público para a lista privada e imprime só contagens
- Então `manutencao/mover-excecoes-de-termo.sh [ARQUIVO]` lê a lista pela configuração e o arquivo público (padrão `verificar-generico.permitidos` na raiz do kit), move para a lista, como `permitido:<linha>`, cada exceção do arquivo que a camada de termos casa, e a tira do arquivo público; as linhas `permitido:` da lista não contam como termo
- E imprime só as contagens, `mover-excecoes-de-termo: movidas N, mantidas M`, e nunca texto de exceção nem de termo; rodado de novo, move 0
- E mantém no arquivo público as exceções de padrão, os comentários e as linhas vazias, na ordem
- E sem lista, sai 2 com a mensagem de falta e sem saída em stdout
- E o teste usa listas inventadas na configuração isolada, e a IA nunca roda o script na lista real
- E a mutação (um `set -x` injetado no script, que imprimiria as linhas) faz o teste falhar

Verificação:
1. `sh tests/mover-excecoes-de-termo.test.sh > /dev/null`
   resultado: código 0. O teste usa listas e arquivos públicos inventados e confere o que sai, o que fica, a repetição e que stdout e stderr não trazem texto de exceção nem de termo.
2. `! grep -n 'set -x' manutencao/mover-excecoes-de-termo.sh`
   resultado: código 0, sem nenhuma linha achada.
3. `t=$(mktemp -d) && : > "$t/publico" && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/mover-excecoes-de-termo.sh "$t/publico" > "$t/out" 2> "$t/err"; test $? -eq 2 && test ! -s "$t/out" && grep -qF 'sem a lista de termos' "$t/err"`
   resultado: código 0. Sem lista, o script sai 2 com a mensagem de falta.
4. `t=$(mktemp -d) && printf 'termo-inventado-x\n' > "$t/lista" && printf '# c\n*.md:termo-inventado-x\n*.sh:outra-excecao\n' > "$t/publico" && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/mover-excecoes-de-termo.sh "$t/publico" > "$t/out" 2>&1 && grep -qFx 'mover-excecoes-de-termo: movidas 1, mantidas 1' "$t/out" && ! grep -qF 'termo-inventado-x' "$t/out" && grep -qFx 'permitido:*.md:termo-inventado-x' "$t/lista" && ! grep -qF 'termo-inventado-x' "$t/publico" && grep -qFx '*.sh:outra-excecao' "$t/publico" && env -u PRUMO_SO_PADROES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$t/lista" HOME="$t" XDG_CONFIG_HOME="$t/cfg" sh manutencao/mover-excecoes-de-termo.sh "$t/publico" > "$t/out2" 2>&1 && grep -qFx 'mover-excecoes-de-termo: movidas 0, mantidas 1' "$t/out2" && test "$(grep -c '^permitido:' "$t/lista")" -eq 1`
   resultado: código 0. Com uma lista e um arquivo inventados, o script move 1, mantém 1, imprime só as contagens, deixa a exceção de padrão no arquivo público e, rodado de novo, move 0 sem duplicar a linha da lista.
5. `grep -qF 'GIT_CONFIG_GLOBAL' tests/mover-excecoes-de-termo.test.sh && grep -qF 'prumo.termos' tests/mover-excecoes-de-termo.test.sh`
   resultado: código 0. O teste isola a configuração global e aponta `prumo.termos` para a lista inventada, nunca para a real.
6. `d=$(mktemp -d) && cp manutencao/mover-excecoes-de-termo.sh "$d/" && { printf 'set -x\n' | cat - "$d/mover-excecoes-de-termo.sh" > manutencao/mover-excecoes-de-termo.sh; sh tests/mover-excecoes-de-termo.test.sh > /dev/null 2>&1; r=$?; cp "$d/mover-excecoes-de-termo.sh" manutencao/mover-excecoes-de-termo.sh; test $r -ne 0; }`
   resultado: mutação; código 0. Com o `set -x` injetado, o teste falha, porque o trace imprime as linhas. Roda com a mudança da tarefa no índice, que não é tocado.

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 071226-cada-sinal-ensina-o-plano
justificativa: 7 tarefas; o script de conversão (T-1714) vem primeiro, porque o dono o roda na lista real antes da trava (T-1708), que depende dele e leva o arquivo público limpo no commit; o pre-push, a conferência do testar.sh e o preparo e a publicação dependem da trava; o safety-net e a documentação escrevem arquivos disjuntos e saem na primeira etapa
parada: antes da T-1708, o dono decide sobre os termos do arquivo público, porque o commit dela tira essas linhas e o diff mostraria no GitHub quais eram termo (a se forem sensíveis, o D6 roda antes e a T-1708 só sobe depois dele; b se não forem, o dono registra no plano, sem citar os termos, por que não são sensíveis); com a etapa 1 já enviada e a origin/desenv em dia, o dono roda o script de conversão na lista real; do script ao commit da T-1708 não entra commit nenhum (comunicado, emenda, nota da parada e o registro do (b) sobem antes do script ou entram num commit depois do da T-1708), porque um commit nesse intervalo leva o arquivo antigo na árvore e o pre-push com a trava nova recusa o envio; sem uma das duas decisões a T-1708 não sobe, e a etapa 2 é só ela

### T-1708 — Sem lista, a trava recusa, o modo só padrões vale no CI de PR, a exceção de termo vem da lista privada, e a trava nunca imprime o texto casado [concluida]
- refs: AC-1708, AC-1709, AC-1716, AC-1717, AC-1718
- depende: T-1714
- motivo_depende: o teste da trava usa o script de conversão, e o dono o roda na lista real antes desta tarefa, que leva o arquivo público limpo no commit
- escreve: manutencao/verificar-generico.sh, tests/verificar-generico.test.sh, tests/gerar-historico.test.py, tests/empacotamento.test.sh, tests/portas.test.sh, tests/atualizar.test.py, tests/atualizar-caracterizacao.test.py, verificar-generico.permitidos, docs/LEIA-ME.md
- possui: -
- le: manutencao/mover-excecoes-de-termo.sh, @tests/raiz.test.py
- contexto: o D1 de `## Decisões`, com as mensagens literais do texto. Na trava: a lista sem linha útil (só vazias, comentários ou linhas `permitido:`) sai 2; o modo `PRUMO_SO_PADROES=1` vale só com `GITHUB_ACTIONS=true` e `GITHUB_EVENT_NAME=pull_request`; o modo `--tem-lista` (sai 0 ou 2, sem imprimir nada); o modo `--commit REV` resolve `REV^{commit}` antes de conferir, porque a tag anotada aponta para um objeto de tag. A exceção de termo vem das linhas `permitido:<glob>:<ERE>` da lista (e, no CI, do mesmo segredo), em todos os modos, e vale como as do `verificar-generico.permitidos`, com as mesmas validações, cuja mensagem diz só `linha N da lista`; o `verificar-generico.permitidos` passa pela camada de termos, e o comentário do cabeçalho que diz que ele não passa pela trava muda. A leitura das linhas `permitido:` fica numa função `permitidos_da_lista`, e a linha do achado numa função `saida_do_achado ARQUIVO LINHA MOTIVO TRECHO NLISTA`, cada uma com a abertura `nome() {` em linha própria, porque as mutações do AC-1716 e do AC-1717 as trocam por `sed`. A saída de achado de termo é `arquivo:linha: termo da lista local: linha N da lista`, com o `: ` depois do motivo, que o `manutencao/gerar-historico.py:40` exige. O `verificar-generico.permitidos` limpo vem do passo do dono (rodou o script da T-1714 na lista real): o executor não o edita, só o confere no índice e o leva no commit desta tarefa; sem os termos nele, a trava passa na árvore com a lista real. Nos testes: os casos "sem lista passa" de `tests/verificar-generico.test.sh:83-84` e `:208` e de `tests/gerar-historico.test.py:184-185` mudam; os casos de `:133-138` viram o modo só padrões com `GITHUB_ACTIONS=true` e `GITHUB_EVENT_NAME=pull_request`, e o caso `PRUMO_SO_PADROES=1` fora do CI roda com `env -u GITHUB_ACTIONS -u GITHUB_EVENT_NAME`, porque o CI do kit os traz; os testes que rodam o gerador ou o npm pack montam lista inventada na configuração isolada; o "sem lista" roda com `env -u PRUMO_SO_PADROES`. `tests/empacotamento.test.sh` e `tests/portas.test.sh` trazem a trava do working tree para o kit temporário, como já trazem o gerador (`tests/empacotamento.test.sh:65`, `tests/portas.test.sh:49`); o `tests/atualizar.test.py` e o `tests/atualizar-caracterizacao.test.py` seguem com lista inventada. O `tests/raiz.test.py` cita o arquivo de exceções: confira que segue valendo. Só a chave `prumo.termos` vale (D1): saem o caminho padrão `termos-proibidos` da trava (`manutencao/verificar-generico.sh:104`) e do comentário do cabeçalho (`:11`), e o `docs/LEIA-ME.md:44` deixa de citá-lo; os testes que gravavam a lista nesse caminho (`tests/verificar-generico.test.sh:45-46`, `tests/gerar-historico.test.py:186-190`) passam a gravar o arquivo e a apontar a chave na configuração isolada; caso novo: o arquivo no caminho padrão, sem a chave, sai 2. Nunca abrir nem imprimir o conteúdo da lista, e nunca editá-la. O gerador não é editado.
- prova: os itens do AC-1708, do AC-1709, do AC-1716, do AC-1717 e do AC-1718
- verifica: for a in AC-1708 AC-1709 AC-1716 AC-1717 AC-1718; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1709 — O pre-push recusa o envio com termo na história, e a tag com termo na árvore ou na mensagem [concluida]
- refs: AC-1710, AC-1711
- depende: T-1708
- motivo_depende: o pre-push chama a trava com `--commit` e com `--mensagem`, e a trava com esses modos e com o hash de exceção é a da T-1708
- escreve: .githooks/pre-push, tests/pre-push.test.sh
- possui: -
- le: -
- contexto: o pre-push de branch continua com `--commits $local --not --remotes` (a faixa que pega o termo que entra e sai). O pre-push de tag `v*` roda `sh manutencao/verificar-generico.sh --commit "$local"` com a lista, passa só o corpo da mensagem pelo `--mensagem` (arquivo temporário), lido com `git for-each-ref --format='%(contents)'` sobre o nome da ref local, e recusa a tag se a trava acusar. Nunca `git cat-file tag`: traz o cabeçalho `tagger`, com e-mail, que a regra de e-mail acusa. O teste ganha o caso da tag com e-mail fora do domínio de exemplo no tagger (montado por partes, porque o arquivo passa pela trava), que tem de ser aceita. Não roda o gerador do pacote na tag: isso fica com o D5. O teste cria o repositório temporário e o remoto bare, isola HOME e monta a lista inventada no config do próprio repositório temporário. O teste é novo e entra na suíte sozinho (`testar.sh` pega `*.test.sh`).
- prova: os itens do AC-1710 e do AC-1711
- verifica: for a in AC-1710 AC-1711; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1710 — Os safety-nets recusam, numa cópia do kit, as formas de escape listadas no D2 [concluida]
- refs: AC-1712
- depende: -
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.test.sh, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: o D2 de `## Decisões`, com as formas de resolução (`git -C X`, `cd X && git`, `cd X; git`, `(cd X && git …)`, `pushd X`, `env -C X`), as famílias de bloqueio (`-c`, `--config-env`, `GIT_CONFIG_*`, `GIT_DIR`, `--git-dir`, `--work-tree`, `--no-veri…`, `-n` e `n` em grupo curto, a definição de `PRUMO_SO_PADROES`, a gravação de `prumo.termos`, `gh api` com método de escrita em contents ou git, explícito com `-X` ou `--method`, ou implícito com `-f`, `-F`, `--field`, `--raw-field` ou `--input`, e o GET explícito libera), e todo `gh api graphql`, porque o kit não usa graphql; os casos de teste cobrem o simples, o com `--input` e o com `-F query=@arquivo`) e o reconhecimento da cópia do kit (`manutencao/verificar-generico.sh` OU `remote.origin.url` de bsdesenv/prumo). A mensagem diz `git config core.hooksPath .githooks`. Numa cópia do kit, Write e Edit (e o `apply_patch`) no arquivo da lista (o caminho resolvido de `prumo.termos`), em `~/.gitconfig` e em `~/.config/git/config` também são recusados, pelo bloqueio por caminho de `safety-net.sh:632-639`. No `safety-net.test.mjs`, o caso de `:280` (PONTE, fora do kit) segue com o mesmo resultado, e o de `:281`, que roda na raiz do kit (RAIZ), vira `BLOQUEIA`; o comentário de `:277-279` acompanha. O `safety-net.js` não é editado: só repassa ao sh. Todos os casos novos rodam em cópias temporárias.
- prova: os itens do AC-1712
- verifica: for a in AC-1712; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1711 — O testar.sh fora do CI exige ganchos e lista, com a instrução, e pergunta à trava se há lista [concluida]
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

### T-1712 — O preparo lê a lista do segredo com máscara, o publicar confere o --commit antes do publish, e o testar.yml tem o preparo em cada perna [concluida]
- refs: AC-1714
- depende: T-1708
- motivo_depende: o `--commit "$GITHUB_SHA"` do publicar.yml e o `PRUMO_SO_PADROES=1` do fork são os modos que a T-1708 cria
- escreve: manutencao/preparar-lista-ci.sh, tests/preparar-lista-ci.test.sh, .github/workflows/testar.yml, .github/workflows/publicar.yml, tests/publicacao.test.sh
- possui: -
- le: -
- contexto: o D5 de `## Decisões`. O preparo `manutencao/preparar-lista-ci.sh` lê `PRUMO_TERMOS`; sem ele, ou sem `GITHUB_ACTIONS=true`, sai 1 com `preparar-lista-ci: segredo PRUMO_TERMOS ausente; sem a lista não se publica`; grava em `${RUNNER_TEMP:-${TMPDIR:-/tmp}}/prumo-termos` com `umask 077`; emite `::add-mask::<linha>` por `printf` para cada linha útil, as linhas `permitido:` inclusive, antes de qualquer outra saída; sem `set -x`; a exigência de `GITHUB_ACTIONS=true` ocupa uma única linha, a única do script que cita `GITHUB_ACTIONS` (a mutação do AC-1714 a tira por `grep -v`); roda `git config --global prumo.termos <arquivo>`; imprime só `preparar-lista-ci: lista pronta, N linhas`. O `publicar.yml`: preparo com `env: PRUMO_TERMOS: ${{ secrets.PRUMO_TERMOS }}` no passo, depois `sh manutencao/verificar-generico.sh --commit "$GITHUB_SHA"`, depois `sh testar.sh`, depois `npm stage publish`; nada de `PRUMO_SO_PADROES` nele. O `testar.yml`: um passo de preparo antes do passo `sh testar.sh`, sem `matrix` nele, vale para todas as pernas; o passo de pull request de fork (`github.event.pull_request.head.repo.full_name != github.repository`, junto de `github.event_name == 'pull_request'`) põe `PRUMO_SO_PADROES=1` no lugar do preparo, e o `PRUMO_SO_PADROES` não aparece em outro passo; os passos começam por `      - ` (seis espaços), porque os itens do AC-1714 dividem o arquivo assim. O `tests/publicacao.test.sh` troca a regra de `:130` por exatamente um `secrets.` (o `PRUMO_TERMOS`) no env do passo, e confere que nenhum workflow usa `pull_request_target`. O teste do preparo usa lista inventada, isola HOME, GIT_CONFIG_GLOBAL, GIT_CONFIG_NOSYSTEM e RUNNER_TEMP, e compara o sha256 de `git config --global --get prumo.termos` antes e depois, sem imprimir o valor.
- prova: os itens do AC-1714
- verifica: for a in AC-1714; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1713 — A documentação ganha a seção "Se um termo chegar ao GitHub", com oito passos e sem hash [concluida]
- refs: AC-1715
- depende: -
- escreve: docs/DOCUMENTACAO.md
- possui: -
- le: -
- contexto: a seção nova de `docs/DOCUMENTACAO.md`, com os oito passos do D6 de `## Decisões`, na ordem e com as palavras do dono. Sem hash, sem termo e sem nome de máquina. Ache o lugar pela seção de erro de montagem do próprio arquivo. O texto cita só "o incidente de 06-07/12/2026" e diz que a história foi reescrita em 08/12/2026 e que o procedimento serve para uma repetição. O passo 6 traz `git fetch origin --force --tags` antes do `reflog expire` e do `gc`, na mesma linha, nessa ordem, com o motivo (o fetch comum não troca tag que já existe, e a tag antiga segura a história velha). O passo 8 traz a despublicação provada: `npm unpublish PACOTE@VERSÃO --loglevel=http` mostrando `PUT 200`, com `npm login` antes e `npm logout` depois; sem login, o npm responde 404, e o comando imprime sucesso mesmo assim.
- prova: os itens do AC-1715
- verifica: for a in AC-1715; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -

### T-1714 — O script versionado move as exceções de termo do arquivo público para a lista privada e imprime só contagens [concluida]
- refs: AC-1719
- depende: -
- escreve: manutencao/mover-excecoes-de-termo.sh, tests/mover-excecoes-de-termo.test.sh
- possui: manutencao/mover-excecoes-de-termo.sh
- le: -
- contexto: o D1 de `## Decisões`, a parte da conversão. `sh manutencao/mover-excecoes-de-termo.sh [ARQUIVO]`: o arquivo público é o argumento, ou `verificar-generico.permitidos` na raiz do kit; a lista vem da configuração (`git config --get prumo.termos`), e sem ela o script sai 2 com `mover-excecoes-de-termo: sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)`. Uma linha do arquivo público (`<glob>:<ERE>`) é exceção de termo quando a camada de termos a casa: `grep -qiE -f` com as linhas da lista que não são comentário nem `permitido:`, o mesmo teste da trava. Cada uma vai para o fim da lista como `permitido:<linha>`, se ainda não estiver lá, e depois sai do arquivo público, que se regrava por arquivo temporário com `mv`; comentários, linhas vazias e exceções de padrão ficam, na ordem. Imprime só `mover-excecoes-de-termo: movidas N, mantidas M`, nunca texto de exceção nem de termo; sem `set -x`; rodado de novo, move 0. O teste usa lista e arquivo público inventados, na configuração isolada (HOME, XDG_CONFIG_HOME e GIT_CONFIG_GLOBAL; `prumo.termos` por `GIT_CONFIG_COUNT`), e confere o que sai, o que fica, a repetição e que stdout e stderr não trazem texto de exceção nem de termo. Rodá-lo na lista real é passo do dono, depois da etapa 1; o executor nunca o roda na lista real, nunca abre nem imprime o conteúdo dela, e nunca a edita.
- prova: os itens do AC-1719
- verifica: for a in AC-1719; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/081226-nenhum-termo-chega-ao-github.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/081226-nenhum-termo-chega-ao-github.md
- executor: mecanico
- decidir: -
```

## Comunicados

## Execução

## Juízo da trava (09/12/2026)

O juiz da lente trava e segurança achou, com prova, quatro falhas e dois furos do mesmo mecanismo:
- a linha `#` na mensagem guardada;
- o commit de merge fora da faixa;
- o prefixo (`timeout`, `nice`, `stdbuf`) que escondia o git do safety-net;
- a tag conferida pela ref local;
- a exceção do arquivo público que calava achado de termo;
- o arquivo binário pulado pelo `grep -I`.

Tudo foi corrigido com teste antes do código, em 60b0660, 063dd5e e a12b389. O CI ficou verde nas três pernas.

Também em 09/12/2026, foram feitos os passos do dono: o segredo `PRUMO_TERMOS` foi gravado antes do envio da T-1712, e a varredura e o bloqueio de segredos (D7) foram ligados no repositório.

Ficam para a revisão completa, registrados aqui:
- Autor, committer e tagger não passam pela camada de termos. A medição de 09/12/2026 deu zero casamento em nomes de caminho, de branch e de tag.
- Depois de um filter-repo (D6), o push sem refs remotas é recusado pelos commits antigos do arquivo público. A recusa é para o lado seguro, mas o D6 precisa de um passo para isso.
- Toda branch viva recebe o desenv antes do próximo push, senão roda a trava antiga.
- `git rebase`, `cherry-pick`, `revert` e `am`, e o `gh pr create`/`gh release`, não passam pelo safety-net nem pela trava.
