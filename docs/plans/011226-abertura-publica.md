# Abertura pública: repositório limpo, README de entrada e site

**Data:** 01/12/2026 · status: concluído em 01/12/2026, o repositório é público (`gh repo view`: PUBLIC), o site está em `docs/site/` com o `.github/workflows/site.yml` e o pacote `@bsdesenv/prumo` está no npm (`npm view @bsdesenv/prumo version`: 1.4.1); a v1.6.0 do registro é a numeração de antes do v1.0.0

O dono pediu o README como porta de entrada (o porquê, o começo e o guia de comandos), um site no
GitHub Pages em `prumo.bsdesenv.com.br` e o repositório público, sem que nada tenha vazado em
commit nenhum. É o caminho (b) do S3 da [segunda revisão](301126-revisao-2-para-merge.md), que ficou
como projeto próprio.

## 1. O que a auditoria achou

Toda versão de arquivo de todas as refs (1.723 blobs, 267 commits, 7 tags), as mensagens e os
metadados dos commits, contra a lista local de termos, os padrões da trava e padrões de chave e
token.

| Onde | Achado |
|---|---|
| Árvore de hoje (`main` e `desenv`) | Limpa, só as exceções do `verificar-generico.permitidos` |
| Versões antigas de arquivo | Nomes de outros projetos, caminhos do servidor e um usuário pessoal em link |
| Mensagens de commit | Nomes de outros projetos em 8 commits e 77 linhas de marca de ferramenta de IA |
| Autor e committer | O e-mail pessoal em todos os commits e tags, e outro e-mail no primeiro |
| Chaves, tokens e senhas | Nenhum, em versão nenhuma |
| GitHub | 0 PR, 0 issue, 75 execuções de CI com log |

A trava cobria a árvore, as mensagens de cada push e o histórico que o pacote leva. O histórico git
inteiro, que vira público junto com o repositório, ela nunca olhou.

## 2. Decisões

| # | Decisão | Quem | O que valeu |
|---|---|---|---|
| D1 | Repositório novo em vez de reescrever o atual | dono, com a recomendação | Reescrever tira só o que a lista conhece; o repositório novo expõe só o que se audita inteiro. O antigo fica privado, renomeado |
| D2 | O histórico público começa na v1.5.1, não num commit só | delegada ao sênior | O experimento de atualização e a migração provam a subida a partir da tag anterior; sem ela, a prova some. A árvore da v1.5.1 passa limpa na auditoria e entra sem os planos, que vêm da `main` |
| D3 | `main` num commit só sobre a v1.5.1; os commits da `desenv` um a um | delegada ao sênior | As 134 versões intermediárias ficam fora; os commits recentes já passaram pela trava com a lista e são revistos de novo na faixa |
| D4 | Autoria pelo e-mail noreply do GitHub | dono | O nome fica, que é autoria; os e-mails saem |
| D5 | Publicação no npm, pelo CI, com aprovação por 2FA | dono | O pacote não leva conteúdo do histórico antigo, só hashes |
| D6 | O e-mail da conta do npm fica nos metadados do pacote | dono | O npm publica o e-mail de todo mantenedor; é a identidade de quem desenvolve o kit |
| D7 | Nenhum outro projeto, dado ou credencial no kit, hoje nem no futuro, nem nos scripts, testes e exceções públicos | dono | A trava não pode ser ela mesma o vazamento: o que ela protege mora só na lista local, e os testes usam nomes inventados |
| D8 | Sem nova reescrita do histórico público | dono | A auditoria não achou chave, senha, dado pessoal nem nome que identifique; o que vier depois, a trava barra |

## 3. O que se fez

- **Histórico legado.** As versões de antes do histórico público moram em
  `scripts/kit/historico-legado/`: o `pecas.json` com os hashes de cada origem e, em `objetos/`, o
  conteúdo das do `pre-commit`, que a migração das listas lê. O `gerar-historico.py` junta os hashes
  aos do git e confere cada objeto (nome igual ao hash do conteúdo, e passa pela trava); o
  `atualizar.py` faz o mesmo quando roda de um clone. Prova: `gerar-historico.test.py` e
  `atualizar-ajustes.test.py`, com mutação de cada regra.
- **Trava sobre cada commit.** O `--commits` confere a mensagem e a árvore de cada commit, com as
  exceções que aquele commit trazia, e aceita a faixa em vários argumentos. O `.githooks/pre-push`
  roda isso com a lista local sobre o que o remoto ainda não tem. Prova: `verificar-generico.test.sh`.
- **README** reescrito como porta de entrada, e **site** em `docs/site/index.html`, publicado pelo
  `site.yml`, com as mesmas regras de cadeia dos outros workflows e o comando no portão de versão.
- As menções a repositório privado saíram das docs, do roteador de instalação e dos workflows. Um
  identificador de caso real saiu de um plano antigo.

## 4. A migração, executada

1. O `historico-legado` saiu do repositório antigo: 165 versões de 45 origens que o novo não tem, e
   o conteúdo das 7 do `pre-commit`. As linhas desses objetos que não estão no `pre-commit` de hoje
   foram lidas uma a uma: só o hook genérico do kit.
2. O repositório novo tem a árvore da v1.5.1 sem `docs/plans/` (tag `v1.5.1`), a `main` num commit e
   os commits da `desenv` em cima, com a autoria noreply e sem marca de IA. A ponta da `desenv` é
   igual, árvore por árvore, à do repositório antigo, mais o legado e a correção do teste.
3. A auditoria do repositório novo achou o que a trava de cada commit não acusa, porque cada commit
   vale pelas exceções que trazia: o endereço de um repositório privado no README e nas exceções da
   v1.5.1, e o identificador de caso nas árvores de antes da correção. Os dois saíram de toda árvore
   na montagem; o README não é peça, e nenhum hash de peça mudou. Depois disso, a varredura inteira
   (545 blobs, 21 commits, a tag) não acha nada fora do que o dono aceitou.
4. O `empacotamento.test.sh` esperava no tarball o conteúdo de toda versão do histórico; passou a
   descontar a versão legada só com o hash, como o gerador faz. O `testar.sh` saiu verde no
   repositório novo.
5. O antigo virou `bsdesenv/prumo-privado`, privado e arquivado, com um `git bundle` e o `.git`
   em `~/backups-ia/`. O `bsdesenv/prumo` novo nasceu privado e recebeu `main`, `desenv` e
   `v1.5.1` pelo `pre-push`, com a lista local. A pasta de trabalho passou a usar o `.git` novo.
6. Prova com os quatro projetos que usam o kit, em cópias da camada de IA: o diagnóstico do
   `atualizar` pelo kit antigo e pelo novo sai igual, arquivo por arquivo. Sem o legado, duas cópias
   intactas de um deles passariam a editadas.

Clone do kit feito antes da troca, em outra máquina, não atualiza mais: o histórico novo não tem
relação com o antigo. Clone de novo.

## 5. A abertura, a pedido do dono

- O README e o site foram refeitos para quem chega: o caminho da tarefa do pedido ao commit, os
  números do kit, a saída real do instalador (de uma simulação pelo pacote empacotado, num projeto de
  exemplo) e as perguntas de quem chega. O site segue uma prancha de projeto: branco, preto,
  concreto e o amarelo de segurança só no comando de instalação.
- O repositório ficou público, e o Pages ligou com build por workflow, ainda sem o domínio: com o
  domínio ligado antes do DNS, o endereço do `github.io` redirecionaria para um que não responde.
- O instalador passou a usar a identidade do site, a pedido do dono: a placa `>_` do logo na
  abertura, a tinta e o cinza quentes, e o amarelo de segurança como único acento, no lugar do azul e
  do lilás. Decidido como sênior: o destaque é o negrito da tinta do terminal e a marca é tinta
  sobre amarelo, que se lê em fundo claro e escuro; o aviso vai para o âmbar, para não se confundir
  com o acento. A saída real do site e a `instalador.png` foram refeitas a partir dele.
- O DNS não saiu desta máquina: o uso da sessão do navegador no painel do Cloudflare foi barrado
  pelo controle de permissões da sessão.

## 6. O que depende do dono

1. ~~Merge da `desenv` na `main`.~~ Feito.
2. ~~Tornar o repositório público.~~ Feito.
3. ~~DNS no Cloudflare e o domínio no Pages.~~ Feito, com HTTPS. Fica para o dono conferir a
   verificação do domínio na organização, que protege o subdomínio.
4. ~~npm.~~ Feito, na ordem abaixo. O publicador confiável se cadastra na página do pacote, então o
   pacote tem de existir antes: a primeira versão é uma reserva `0.0.0`, publicada à mão uma vez só,
   como o [plano do npx](271126-instalador-npx.md#6-o-que-depende-do-usuário) previa.
   1. Conta no npmjs.com com 2FA, de preferência por chave de segurança ou passkey.
   2. A org do escopo de `prumo`, no plano grátis de pacotes públicos (foto do perfil, Add
      an Organization).
   3. A reserva, do terminal: `npm login`, `npm publish` na pasta da reserva, `npm deprecate` da
      `0.0.0` e `npm logout`, para nenhum token ficar na máquina.
   4. O publicador confiável, nas configurações do pacote: GitHub Actions, a org e o repositório do
      kit no GitHub, `publicar.yml`, sem environment, sem publish direto e sem dist-tag. A primeira
      publicação tem de sair em até 2 dias, senão a configuração expira.
   5. A tag `v1.6.0` na `main`, logo depois do passo 4: o `publicar.yml` testa, confere a versão e
      deixa a 1.6.0 em stage.
   6. A aprovação com 2FA, na aba Staged Packages do npmjs.com.

   Como saiu: o registro transformou o `npm publish` da reserva num stage e criou sozinho a
   `0.0.0-stage`; a `0.0.0` saiu em seguida, e o `npm deprecate` deixou de ser preciso, porque o
   README dela já manda para a versão nova. O acesso de publicação ficou em 2FA sem token que o
   dispense. A 1.6.0 passou pelo `testar.sh` e pelo portão de versão no runner, saiu com
   proveniência no log do Sigstore e foi aprovada com 2FA. Conferido de fora: `latest` na 1.6.0,
   `npm audit signatures` com assinatura e atestado verificados, e o `npx prumo@1.6.0`
   num projeto de exemplo responde a versão e simula a instalação sem escrever nada.

## 7. Depois da publicação: a auditoria de tudo o que é público

Com a v1.6.0 no npm, a varredura passou por tudo o que alguém de fora vê: cada versão de arquivo do
histórico público, as mensagens e a autoria dos commits e das tags, os logs do CI, os artefatos do
Pages, o site no ar, as versões do pacote no npm e o atestado de proveniência. As imagens foram vistas
uma a uma, com os metadados, porque a trava não lê texto em imagem. O critério foi a lista local sem
as exceções, os padrões de segredo, de dado pessoal, de domínio de órgão e de pasta de servidor, e os
nomes dos projetos ao lado do kit. Nenhuma chave, senha, token ou dado pessoal.

O que ficou para não depender de lembrar:

- A trava barra segredo, dado pessoal, domínio de órgão público e pasta de projeto no servidor sem
  precisar de lista, e por isso também no CI.
- Com a lista e o `prumo.vizinhos`, todo projeto ao lado do kit tem de estar coberto pela lista:
  projeto novo barra o commit e o push até ganhar um termo.
- O `package.json` exige proveniência: o pacote só se publica pelo CI.
- No GitHub, a varredura de segredos e o bloqueio de push com segredo estão ligados.

## 8. Registro

| Data | O que | Commit |
|---|---|---|
| 01/12/2026 | Auditoria, decisões e o mecanismo, na `desenv` | `2fbacb6`, `2bf5813`, `dfa13e4` |
| 01/12/2026 | O repositório novo, privado, com o legado e o teste do empacotamento | `25ae9e8`, `af4e27d` |
| 01/12/2026 | O log local fora do pacote, a v1.6.0 e a tag | `0d63cc3`, `8c8b027`, `v1.6.0` |
| 01/12/2026 | A v1.6.0 no npm, com proveniência, e o selo de volta ao README | `9edd166` |
| 01/12/2026 | A auditoria de tudo o que é público e as travas que ela deixou | |
