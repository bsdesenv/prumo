# Como atualizar um projeto que já tem o ambiente

> Procedimento para rodar **no Claude, dentro do projeto que vai ser atualizado**.
>
> **Uso:** abrir o agente na raiz do projeto e dizer:
> *"Instale o ambiente de IA a partir do projeto prumo."* A mesma frase serve aqui: o teste abaixo decide.
>
> Se a atualização ficou no meio, a frase é *"continue a atualização do prumo"*: no Claude Code e no OpenCode, a skill `prumo` acha o kit. Sem nenhum dos dois, o terminal mostra a frase completa.
>
> A atualização roda pelo npx, com a versão fixada, ou pelo clone. O npx dispensa o kit clonado:
> `npx @bsdesenv/prumo@1.14.0 atualizar` só diagnostica, e `--aplicar` escreve. Pelo clone, os
> mesmos comandos são `python3 "$K/atualizar.py"` e `python3 "$K/atualizar.py" --aplicar`. O `git` e
> o `python3` continuam requisitos nos dois caminhos.

---

## Este arquivo não é o `COMO-REPLICAR.md`

| | `COMO-REPLICAR.md` | Este arquivo |
|---|---|---|
| Quando | O projeto **nunca teve** este ambiente | O projeto **já tem** e ficou para trás |
| O que faz | Escreve a `spec/` do zero, entrevistando o usuário | Traz só as peças de máquina novas, sem tocar no conteúdo do projeto |
| Risco | Nenhum, não há o que perder | **Sobrescrever instância calibrada.** É o que este arquivo existe para evitar |

**Rodar o `COMO-REPLICAR` num projeto que já tem o ambiente apaga trabalho.** Ele copia por cima o `spec-analyze` calibrado, a lista de guarda do projeto e os arquivos de `spec/` que descrevem aquele produto. Nada disso está versionado, então não há como recuperar.

**Rodar antes de tudo.** Se o projeto ainda não tem o ambiente, este roteiro não serve: pare e siga o [`COMO-REPLICAR.md`](COMO-REPLICAR.md).

```bash
[ -f spec/produto.md ] && echo "JA TEM: siga este ATUALIZAR.md" || echo "NAO TEM -> PARE: o roteiro e o COMO-REPLICAR.md"
```

**Depois, confira a máquina e deixe o kit em dia**, antes de ler o resto. Com o kit clonado, o bloco faz o pull; sem clone, ele usa o pacote do npx:

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.14.0 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }
if [ -d "$K/.git" ]; then
  if [ -z "$(git -C "$K" status --porcelain --untracked-files=no)" ]; then GIT_TERMINAL_PROMPT=0 git -C "$K" pull --ff-only --quiet || echo "kit: o pull não avançou; segue com o kit como está"; else echo "kit: há mudança local no kit; segue sem pull"; fi
else
  echo "kit: pacote npm, sem pull; a versão é a do pacote"
fi
sh "$K/conferir-maquina.sh"
```

Se o pull trouxe commit, releia este arquivo do começo: o roteiro pode ter mudado. Se a conferência sair com `FALTA`, pare e diga ao usuário o que instalar.

---

## Passo 1 — Backup antes de qualquer coisa

Inegociável, e é o primeiro passo porque, onde a camada de IA não é versionada, nada aqui é versionado (onde é, o git já guarda a camada e o backup do projeto leva só a memória):

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.14.0 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }
bash "$K/backup.sh"
```

Roda o `backup.sh` **do kit**, não o do projeto: o do projeto pode faltar, estar defasado ou, onde a camada de IA é versionada, estar com o `CAMADA` vazio e levar só a memória. O do kit tem o `CAMADA` cheio e por isso empacota a camada inteira antes da atualização, grava onde a checagem 7B procura (`~/backups-ia/`) e leva a pasta de memória junto. Conferir com `tar -tzf` antes de seguir. **Não seguir sem o tar existir.** Onde a camada é versionada, o aviso que o kit imprime no fim (registrar a data no `spec/estado.md`) não se aplica: ali a checagem 7B dá `N/A`.

## Passo 2 — Descobrir o que está para trás

**Antes de comparar, reconhecer o projeto de novo.** Este roteiro não sabe onde as coisas moram aqui: pode ser um framework de front ou outro, `app/` ou `application/`, uma pasta de doc ou nenhuma, um runtime ou dois. O que o kit ganhou desde a última atualização entra **só onde tem alvo**, e sempre com os caminhos deste projeto — nunca com os do kit nem com os do projeto onde a peça nasceu. Peça sem alvo real não reprova nada e dá falsa sensação de cobertura: a tabela "Que peça entra, e por qual sinal", no passo 6 do `COMO-REPLICAR.md`, é a mesma aqui.

E o inverso também vale: **peça que este projeto resolveu de outro jeito fica como está.** Se aqui a doc de uso vive dentro do próprio produto, ou o lint roda por um script próprio, o que muda é a lacuna preenchida, não a estrutura do projeto.

As **cópias diretas** estão no `maquina.json` do kit, e o `atualizar.py` diz o estado de cada uma. As **instâncias**, nunca se trocam: são o Passo 4.

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.14.0 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }
MEM=~/.claude/projects/$(pwd | sed 's/[^A-Za-z0-9]/-/g')/memory
python3 "$K/atualizar.py"   # so diagnostica: ok, modo, defasada, falta, editada, migrar, fora e sobra
```

Sem o kit clonado, o mesmo diagnóstico sai pelo npx — e ele também não escreve nada:

```bash
npx @bsdesenv/prumo@1.14.0 atualizar
```

A cópia sem edição se reconhece pelo histórico do git do kit: `defasada` é igual a uma versão antiga
da origem, e `editada` é diferente de todas — pode ser edição local ou cópia de instalação antiga
que o histórico não conhece. O kit é soberano nas peças dele: o Passo 3 troca a primeira sozinho, e a
segunda só com o sim de quem atualiza. Cada estado tem roteiro em `npx @bsdesenv/prumo@1.14.0 problemas` (a lista inteira está em
`PROBLEMAS.md`).

As **instâncias que faltam** (entraram no kit depois da instalação, ou alguém as apagou) não têm lista aqui: o `atualizar.py` as lê do `maquina.json`, acusa cada uma como `falta`, com o motivo, e o `--aplicar` do Passo 3 as põe no projeto e imprime `voltou`. Só conta a que a instalação traria para as escolhas deste projeto: o agente que ele usa e o opcional ligado. Leia essas linhas; não refaça a conferência à mão. O executor que falta é o que mais custa (`PROMETIDO E INEXISTENTE`, abaixo).

O que o `atualizar.py` não vê é o **conteúdo** das instâncias que existem. Estas conferências ficam:

```bash
echo "=== o CLAUDE.md tem a secao que decide o custo de cada chamada? ==="
grep -q "Operação barata" CLAUDE.md 2>/dev/null && echo "  ok     Operação barata" \
  || echo "  FALTA  a seção Operação barata no CLAUDE.md (modelo em pecas/spec/templates/operacao-barata.md)"
grep -q "statusLine" .claude/settings.json 2>/dev/null && echo "  ok     statusLine" \
  || echo "  FALTA  statusLine em .claude/settings.json: a sessão engorda sem ninguém ver"
grep -q '"allow"' .claude/settings.json 2>/dev/null && echo "  ok     allow de leitura" \
  || echo "  FALTA  allow em .claude/settings.json: cada lint e cada git diff custa um turno"
grep -q 'Agent(claude)' .claude/settings.json 2>/dev/null && echo "  ok     Agent(claude) no deny" \
  || echo "  FALTA  Agent(claude) no deny de .claude/settings.json: o embutido herda o modelo caro da sessão"
grep -q '"effortLevel"' .claude/settings.json 2>/dev/null && echo "  ok     effortLevel" \
  || echo "  FALTA  effortLevel em .claude/settings.json: a sessão abre no esforço do usuário, que pode estar em xhigh, e o raciocínio vira 22% do custo"
grep -q 'preâmbulo pesa\.' CLAUDE.md 2>/dev/null && echo "  ok     regra 7 da Operação barata (O preâmbulo pesa)" \
  || echo "  FALTA  a regra 7 nova na Operação barata do CLAUDE.md (modelo em pecas/spec/templates/operacao-barata.md)"
grep -q "Esforço de raciocínio" spec/roteamento.md 2>/dev/null && echo "  ok     Esforço de raciocínio" \
  || echo "  FALTA  o parágrafo Esforço de raciocínio em spec/roteamento.md (modelo em pecas/spec/templates/roteamento.md)"
grep -q 'teto do dia a dia é `xhigh`' spec/roteamento.md 2>/dev/null && echo "  ok     teto de esforço em xhigh" \
  || echo "  FALTA  o teto de esforço (xhigh; max só por escolha do usuário) no parágrafo Esforço de raciocínio de spec/roteamento.md (modelo em pecas/spec/templates/roteamento.md)"
grep -qsi "a cada cinco respostas" CLAUDE.md AGENTS.md \
  && echo "  FALTA  o aviso-lote avisa a cada três respostas desde 07/11/2026: trocar 'a cada cinco' no CLAUDE.md e no AGENTS.md" \
  || echo "  ok     aviso-lote a cada três no texto do projeto"


echo "=== a tabela de roteamento promete executor que existe, em cada agente do projeto? ==="
# O explore é nativo e não tem arquivo. No OpenCode quem levanta é o explore: o levantamento só existe no Claude Code.
for rt in claude opencode; do
  grep -q "\"$rt\"" spec/_fontes/kit.json 2>/dev/null || [ -d ".$rt/agents" ] || continue
  grep -oE '`(mecanico|pleno|navegador|levantamento|juiz-forte|juiz-medio)`' spec/roteamento.md 2>/dev/null | tr -d '`' | sort -u \
    | while read a; do
        [ "$rt/$a" = opencode/levantamento ] && continue
        [ -f ".$rt/agents/$a.md" ] \
          && printf "  ok     %s (%s)\n" "$a" "$rt" || printf "  PROMETIDO E INEXISTENTE  %s (%s)\n" "$a" "$rt"
      done
done

echo "=== o inventario e a analise usam comando que so o GNU tem? ==="
grep -qs -e '-printf' spec/_fontes/verificar-inventario.sh \
  && echo "  FALTA  o -printf em spec/_fontes/verificar-inventario.sh (Passo 4: trocar o -printf por | sed 's#.*/##' nos exemplos que o projeto manteve; o -printf nao existe no macOS)" \
  || echo "  ok     inventario sem -printf"
grep -s 'stat -[c] ' .claude/skills/spec-analyze/SKILL.md | grep -qv 'stat -f' \
  && echo "  FALTA  o comando de data do arquivo (so do GNU) na checagem 7B em .claude/skills/spec-analyze/SKILL.md (Passo 4: acrescentar || stat -f %m \"\$b\", a alternativa do macOS; o -printf do exemplo da omissao troca como no inventario)" \
  || echo "  ok     analise com a alternativa do stat"
```

**`PROMETIDO E INEXISTENTE` é o achado mais caro deste roteiro.** Significa que a tabela de decisão manda delegar a um agente que não está no disco, então toda tarefa daquele tier roda no modelo principal, com a pré-leitura inteira carregada. Não dá erro, não aparece em log: aparece na fatura, semanas depois. Aconteceu em dois projetos.

E as que **não** se compara assim, porque foram escritas para este projeto:

| Instância | O que ela carrega deste projeto |
|---|---|
| `spec/produto.md` `regras.md` `convencoes.md` `roteamento.md` `glossario.md` `estado.md` `README.md` | O produto inteiro |
| `spec/_IAdoc/AMBIENTE-IA.md` | A descrição do que está instalado aqui |
| `spec/_fontes/feature.md` | Os perfis reais |
| `spec/_fontes/review.md` e os frontmatters | O vocabulário do stack |
| `spec/_fontes/hooks/pre-commit` | O bloco `NAO_VERSIONAR`, se o projeto versiona material de IA, e o `VERSIONAR_APESAR` ao lado dele, a lista de caminhos exatos que passam apesar de um prefixo dela. Vazio no kit, mas o bloco existe mesmo vazio, em duas linhas (`VERSIONAR_APESAR=(` e `)`), que é o formato que o harness reconhece. A ordem, no passo 4: primeiro o laço da exceção, com o idioma `${VERSIONAR_APESAR[@]+"${VERSIONAR_APESAR[@]}"}`, e o título condicional "E cobrir de vez", preservando o `NAO_VERSIONAR` do projeto; só **depois** copiar o `versionamento.test.sh` e rodar |
| `spec/_fontes/hooks/spec-acompanha` | O bloco `GATILHOS` com os caminhos reais |
| `spec/_fontes/hooks/pre-push` | `BRANCH_DEPLOY`, `COMANDO_RELEASE` e `BRANCH_RELEASE` |
| `.github/workflows/release.yml` ou o job no `.gitlab-ci.yml` | A branch de deploy |
| `.claude/skills/spec-analyze/SKILL.md` | As checagens 1 a 4 com os comandos que rodam aqui |
| `.claude/skills/<projeto>/SKILL.md` e as `references/` | O inventário |
| `.claude/skills/<projeto>-qa/SKILL.md` | O procedimento de QA |
| `.claude/agents/mecanico.md` `pleno.md` `navegador.md` `levantamento.md` `etapa.md` `condutor.md` e `.opencode/agents/mecanico.md` `navegador.md` `pleno.md` `etapa.md` `condutor.md` | O nome do projeto e, se ele o pôs, o `cacheTtl` do cabeçalho (skill `consumo`). O modelo é do instalador: placeholder (`<MODELO_LEVE>`, `<MODELO_PLENO>`, `<MODELO_PRINCIPAL>`) vira pendência no Claude Code; no OpenCode, sem escolha, a linha do modelo sai e nada fica pendente. `prumo instalar --etapa modelos --modelo HARNESS:PAPEL=ID` grava o valor. |
| `.claude/agents/juiz-forte.md` `juiz-medio.md` e `.opencode/agents/juiz-forte.md` `juiz-medio.md` | O nome do projeto e, se ele o pôs, o `cacheTtl` do cabeçalho. O modelo de cada juiz é do instalador: `<MODELO_PRINCIPAL>` no `juiz-forte` do Claude Code e no `juiz-medio` do OpenCode, `<MODELO_PLENO>` no `juiz-medio` do Claude Code e no `juiz-forte` do OpenCode. `prumo instalar --etapa modelos --modelo HARNESS:PAPEL=ID` grava o valor, e o placeholder vira pendência no Claude Code; no OpenCode, sem escolha, a linha sai e o juiz usa o que a pessoa já usa. |
| `spec/_fontes/verificar-inventario.sh` | Os caminhos e as categorias de nome deste stack |
| `spec/_fontes/verificar-documentacao.sh` `verificar-comentarios.sh` `verificar-template.sh` | Os caminhos, as extensões e os arquivos de menu e de rota deste stack |
| `spec/_fontes/verificar-entrega.sh` | O bloco de variáveis do topo: o lint, as pastas e extensões do front, o formatador do back e as pastas e extensões dele |
| `spec/_fontes/backup.sh` | O bloco `CAMADA`: vazio onde a camada de IA é versionada |
| `.claude/settings.json` | Os diretórios de build deste front |
| `.mcp.json` `opencode.json` `.opencode/agents/*.md` | Caminhos e modelos |
| `CLAUDE.md` | Tudo |
| A pasta do módulo de vídeo em `docs/` e a skill dele em `.claude/skills/` | O módulo de vídeo saiu do kit em 13/11/2026: instâncias e cópias diretas dele se atualizam pelo README do repositório próprio do módulo |

**Nessas, a novidade do kit entra por edição pontual, nunca por `cp`.** O passo 4 lista o que procurar em cada uma. A exceção é a linha do Passo 4 que manda copiar.

**Escolhas.** Em terminal, o `--aplicar` pergunta a escolha nova que o kit trouxe (hoje, versionar `spec/` e `docs/`) e oferece reabrir as anteriores (agentes, módulos, ignore, versionar, trava), com a resposta atual como padrão. Quem não está em terminal lê a linha `escolhas` do diagnóstico, que diz o gravado e o comando, que é o da linha: `npx @bsdesenv/prumo@1.14.0 instalar --projeto . --reconfigurar` (com o kit clonado, `python3 "$K/instalar.py" --projeto . --reconfigurar`). Escolha não se muda por edição de arquivo.

## Passo 3 — Trazer as cópias diretas

```bash
python3 "$K/atualizar.py" --aplicar
```

Sem o kit clonado, o mesmo `--aplicar` pelo npx:

```bash
npx @bsdesenv/prumo@1.14.0 atualizar --aplicar
```

O diagnóstico do Passo 2 não escreve; é o `--aplicar` que escreve. Ele copia o que está `defasada`,
`falta` ou `modo`, com o modo da origem: toda peça dessas era igual a uma versão do kit, e nada se
perde que o git do kit não guarde. Pelo mesmo motivo, **com o kit sujo em peça do manifesto o comando
recusa** (`--aplicar`, `--trocar` e `--aceitar`): cópia suja não bate com commit nenhum e viraria
`editada` inexplicável no projeto — commitar ou descartar no kit antes.

Se a linha `escolhas` trouxer `desligados`, são módulos opcionais que a pessoa deixou de fora, e ela pode se
arrepender (o release que a instalação desligou por falta do sinal dele não entra na lista). O agente mostra a linha
à pessoa e pergunta no chat, em linguagem simples, com as duas opções da instalação: **Recomendado** (ligar de volta
só o que o kit liga por padrão: custo, rodapé e, quando o projeto tem o sinal dele, release; a linha traz esse
comando, com as flags juntas, e só aparece se há algum desses desligado) ou **Personalizar** (ligar um a um, trocando
`NOME` no comando modelo). Depois roda o comando da escolhida. Nada disso pede terminal nem trava sem ele, e nenhum
dos dois mexe nos modelos nem no git. O opcional de `decide: agente` (navegador e `verificar-*`) nunca entra no
recomendado: segue a regra do agente, a condição do projeto, como na instalação, e só se liga um a um.

- **`editada`** e **`sobra`**: o kit é soberano nas peças dele, e a escolha é de quem atualiza, não do
  agente. Num terminal, o `--aplicar` pergunta peça por peça se troca pela versão do kit (ou apaga a
  sobra) ou mantém a cópia do projeto. **O agente não porta, não mescla e não decide**: ele mostra ao
  usuário o que o diagnóstico listou e pede que rode o `--aplicar` no terminal; ou, com o sim dele na
  conversa, roda `--trocar <caminho>` para uma peça ou `--aceitar` para todas. A cópia que sai vai
  antes a um `tgz` em `~/backups-ia`, com o caminho na tela. No `pre-commit` trocado, as listas do
  projeto passam antes ao `kit.json` (`git.naoversionar`, `git.liberar`, `git.versionar_apesar`),
  também com o resto da cópia editado. A peça mantida fica desatualizada, a versão gravada não avança,
  e o grupo dela espera junto, porque o `maquina.json` agrupa o que só funciona junto: o validador
  de plano com o harness, as fixtures e as frentes, cada hook com o teste dele, o medidor com o
  teste e com o `precos.json` e o `safety-net` com a guarda e o plugin do OpenCode. Não há porte à
  mão nem registro de adaptação: o `adaptadas` de versões antigas é ignorado e sai no `--aplicar`.
  Peculiaridade do projeto entra pela instância que a peça lê (listas, `.claude/guarda.json`); se
  não tem onde morar, é lacuna do kit, e a mudança se faz no prumo, que desce a todos pela
  atualização.
- **`migrar`**: o kit deixou de portar à mão algo que este projeto fazia. Hoje, duas coisas: o `pre-commit` com listas próprias (as listas vão para o `kit.json`, e a cópia do kit entra) e a feature com grafo pendente e sem `devs:` (ganha `devs: 1`, um dev sem frentes). O `--aplicar` faz as duas e diz o que mudou; sem ele, o diagnóstico só aponta.
- **`sobra`**: arquivo que o kit apagou de uma pasta de cópia direta, como as fixtures. A mesma
  escolha da `editada`: no terminal o `--aplicar` pergunta se apaga, e o `--aceitar` apaga com backup.
- **Fora do manifesto:** o `spec/_fontes/hooks/pre-push`, que só entra onde o projeto versiona pelo
  commit (`chmod +x`), e o `spec/_fontes/backup.sh`, que é instância.

O `atualizar.py` também aplica as respostas do `spec/_fontes/kit.json` que são dele: `runtimes` (vence a detecção pelas pastas), `opcionais` (módulo respondido `false` fica fora; o hook do `settings.json` que ainda chama peça dele vira pendência, porque falharia a cada chamada, e sai à mão com as peças). Liga a fiação: hook que o `pecas/claude/settings.json` do kit liga e o `settings.json` do projeto não liga no mesmo evento entra com o comando do kit (`fiacao ligada`), porque a peça desce pela cópia e, sem a fiação, o hook novo nunca roda. E põe nas travas o `"onFailure": "block"` que o kit põe (`trava com a forma que barra`), sem o qual a trava que falha deixa a chamada passar. Põe no `allow` a regra do kit que cita peça ou instância presente no projeto (`allow do kit posto`), quando nenhuma regra do `allow`, do `ask` ou do `deny` do projeto alcança o script, citando-o em qualquer forma ou por curinga ou prefixo, como `Bash(python3:*)`, porque sem ela cada chamada ao script pede permissão. Para recusar uma, pô-la no `ask` ou no `deny`. Nenhuma regra sai: a do kit cuja peça não existe aqui fica, porque tirar regravaria o `settings.json` de toda instalação nova e o opcional decidido depois perderia o `allow`. As três regravações seguem a regra do `attribution`: só quando o resto do `settings.json` fica igual byte a byte; com formato próprio, a pendência traz o trecho exato a colar e não segura a versão. E põe o `attribution` vazio no `settings.json` onde falta, porque nenhum projeto leva a marca do Claude Code no commit nem no PR. Projeto sem `kit.json`, ou sem essas chaves, ainda não respondeu, mas num projeto instalado o estado responde sozinho: o runtime está na pasta (`.claude/`, `.opencode/`) e o opcional está na peça instalada (`.claude/medir-consumo.py`, `.github/workflows/release.yml` ou o job no `.gitlab-ci.yml`). Gravar o que o estado mostra, relatar no Passo 7, e perguntar (item 11 do Passo 4 do `COMO-REPLICAR.md`) só o que o estado não responde, como um módulo instalado pela metade.

Peça nova de cópia direta entra no `maquina.json`, nunca numa lista deste arquivo.

Se `.opencode/plugins/` não existir, criar a pasta:

```bash
mkdir -p .opencode/plugins
```

O OpenCode cria sozinho o `.opencode/node_modules` ao abrir, então não há `npm install` a rodar. O kit é da linha 1.x do OpenCode, porque o `safety-net.js` é da API de plugin da 1.x, e na 2.x a trava some sem erro; o `atualizar.py` acusa o CLI na 2.x.

## Passo 4 — Portar à mão o que é instância

Para cada item abaixo, **conferir se já existe antes de acrescentar**. Projeto atualizado duas vezes não pode ganhar a mesma seção duplicada.

| Onde | O que procurar, e acrescentar se faltar |
|---|---|
| `.claude/agents/` e `.opencode/agents/` | Os executores **`mecanico`** e **`pleno`**, os mesmos papéis no OpenCode, mais o **`levantamento`**, o **`navegador`** (este só com MCP de navegador e skill de QA instalada) e o condutor **`etapa`**, que conduz a fase aprovada etapa por etapa, nos dois runtimes (o `explore` do OpenCode não tem arquivo, é declarado no `opencode.json`). Os juízes **`juiz-forte`** e **`juiz-medio`**, nos dois runtimes, são o painel que o `verificar-plano.sh` imprime: o procedimento, com orçamento de turnos, cruzado e registro `## Conferência`, está em `spec/_fontes/juiz.md`. No OpenCode, os arquivos são `mecanico.md`, `navegador.md` e `pleno.md`; o `navegador.md` também é condicional ao MCP de navegador. Copiar do kit, preencher o nome do projeto e deixar o modelo para o instalador. **É a correção de maior retorno deste roteiro**: sem eles a tabela de `roteamento.md` promete executor barato que não existe |
| `.claude/agents/` e `.opencode/agents/` | A regra do `escreve` na **`etapa`**, no **`pleno`** e no **`mecanico`** (modelos em `pecas/*/agents/`): "O `escreve` é previsão. Quem executa muda também o arquivo de fora dele que o AC ou o teste pedir, e o diz no retorno. Não toca no arquivo de outra frente, no de tarefa que roda ao mesmo tempo, nem no de trava. AC, contrato e decisão do plano não mudam na execução. No teste, muda só a afirmação que o AC mudou: nada se apaga, pula nem afrouxa." Na `etapa`, o item da árvore suja deixa de bloquear por arquivo fora do `escreve`. No **`condutor`**, trazer do modelo o "Depois de cada retorno": ele segue com a árvore limpa, salvo o que a `etapa` nomeou em `RESTA`. O `atualizar` acusa a `etapa` antiga pela linha `etapa` da saída; as outras, confira a frase |
| `.claude/agents/` e `.opencode/agents/` (`etapa` e `condutor`) | A espera longa do CI: o item 14 da `etapa` ("Pendente") e o item 4 do `condutor` ("Fechamento da fase"), modelos em `pecas/claude/agents/` e `pecas/opencode/agents/`. No Claude Code, `ci --esperar --longo` e `ci --fechar --longo` numa chamada só, em segundo plano (`run_in_background`), nunca em primeiro plano; no OpenCode, `ci` sem `--longo` em chamadas de 9 minutos, somadas até 2 horas. Se ainda estiver o teto antigo, trocar; o pendente no teto segue `STATUS: bloqueado` com `CI pendente` |
| `spec/_fontes/feature.md` e `spec/_fontes/erros-de-montagem.md` | No `feature.md`, o `escreve` é previsão e o arquivo de uma frente que importa o de outra reprova o plano (`compartilhados` vale só entre planos). No catálogo, a classe `uso-entre-frentes` e a `escreve-sem-o-teste` como aposentada (o aviso saiu da 1.7.0) |
| `spec/roteamento.md` | A tabela de decisão nomeando **subagente**, não modelo solto, mais a segunda tabela dizendo onde cada nome é declarado nos dois runtimes. Modelo em `pecas/spec/templates/roteamento.md` |
| `spec/roteamento.md` | Na delegação: o gatilho do `review` restrito a **3 ou 4 fases ou antes de fechar feature**. Se estiver escrito "qualquer tarefa de subagente", trocar: o revisor relê a spec inteira a cada chamada |
| `spec/_fontes/review.md` | A seção **"Quando você roda"** e a **tabela de leitura proporcional ao diff** no lugar da lista de quatro arquivos. Conferir também o `model:` dos dois `review-frontmatter-*.txt`: o modelo do degrau de revisão de cada runtime (leve no Claude Code, médio no OpenCode), porque `inherit` faz o review rodar no tamanho do principal. Corpo em `pecas/spec/templates/review.md`. Reinstalar com `./spec/_fontes/instalar-review.sh` |
| `spec/convencoes.md` | Na seção de verificação: a linha **"rodar só a camada que o diff tocou"**. Sem ela um diff de front dispara a suíte inteira do backend |
| `.claude/skills/<projeto>/` | Inventário em **carga sob demanda**: `SKILL.md` com o que não se descobre por comando mais a tabela "considere derivar do código", e `references/backend.md` e `references/frontend.md` com o resto. Modelo em `pecas/spec/templates/inventario.md` |
| `spec/_fontes/verificar-inventario.sh` | Copiar do kit e preencher. **Rodar antes de dar por pronto:** a primeira rodada quase sempre acha nome morto, e corrigir o inventário faz parte da atualização |
| `.claude/skills/spec-analyze/SKILL.md` | Checagem **3** chamando o script, checagem **2** apontando para a referência de front, e a nota de que as duas olham direções opostas. Modelo em `pecas/spec/analyze/SKILL.md` |
| `spec/convencoes-processo.md` | Extrair de `convencoes.md` as seções de estilo de plano e de destino de arquivo novo, e deixar um ponteiro no lugar. São ~50 linhas cobradas hoje em toda tarefa de código, que só servem na fase de plano |
| `CLAUDE.md` | Pré-leitura **granular** no lugar de "ler produto e regras sempre", e a linha de **delegar o mecânico**. As duas se pagam: são as que evitam a leitura desproporcional e o executor caro |
| `CLAUDE.md` | A seção **Operação barata**, de `pecas/spec/templates/operacao-barata.md`: as sete regras em ordem de impacto medido, mais a tabela de output. **É o item de maior retorno deste roteiro inteiro** — a medição de 01/09/2026 mostrou 92,5% das respostas gastando uma ida ao servidor para uma única ferramenta, num contexto médio de 243k. Se o arquivo já tiver uma seção de economia de tokens, substituir: a antiga fala de tamanho de texto, e o que custa é o número de chamadas. **Se a seção é a de antes de 07/10/2026, colar de novo em vez de remendar** (o Passo 2 diz qual dos dois textos o projeto tem): a regra 6 virou "Delegar é o padrão" e nomeia os embutidos negados, com o `claude`; a 7 deixou de ser "O preâmbulo pesa menos que a conversa" e virou "O preâmbulo pesa"; e a abertura passou a contar a conta em releitura, gravação e saída, com a medição na seção 3.10 do `AMBIENTE-IA.md`. Medição de 07/10/2026, com a seção aplicada: custo por chamada 2,7× menor e contexto médio de 70k |
| `.claude/settings.json` | O bloco **`env`** com `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, `BASH_MAX_OUTPUT_LENGTH` e as três chaves da espera do limite (`CLAUDE_CODE_RETRY_WATCHDOG`, `CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS` e `CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS`), o bloco **`statusLine`** apontando para `.claude/statusline.py`, os agentes `Agent(Explore)`, `Agent(Plan)`, `Agent(general-purpose)` e `Agent(claude)` no **`deny`**, e os hooks **`PostToolBatch`** (aviso-lote), **`PreToolUse`** do Chrome (aviso-delegacao) e do `Agent|Task` (trava-pleno) e do `Bash` (trava-escrita, ao lado do safety-net), **`UserPromptSubmit`** e **`Stop`** (aviso-contexto, que no `Stop` termina toda resposta com a linha do cache), **`PostToolUse`** de Bash/Read (aviso-leitura) e de Write/Edit/MultiEdit (aviso-plano), mais o bloco **`allow`** com leitura e comandos de verificação, inclusive `verificar-plano.sh:*`, `verificar-entrega.sh` e `verificar-entrega.test.sh`: sem eles, cada rodada pede permissão. Sem o hook de lote, a regra é texto lido e não obedecido (medição: 96,3% com uma ferramenta só). Sem `env` e `deny`, o contexto cresce sem limite e agentes embutidos rodando por engano consomem o modelo principal. O `deny` serve para impedir, não para economizar: negar ferramenta comum ou `Skill(...)` não encurta o preâmbulo (achado de 07/10/2026), só o `Agent(...)` sai da lista de ferramentas do modelo. O `atualizar.py --aplicar` põe as três chaves da espera que faltam sozinho; só no `settings.json` de formato próprio ele dá o trecho, para colar à mão. Chave que o projeto já tem, com qualquer valor, fica, e `"0"` em `CLAUDE_CODE_RETRY_WATCHDOG` desliga. Modelo em `pecas/claude/settings.json` do kit |
| `spec/estado.md` | Se as lacunas fechadas já passarem de umas dez, mover o texto delas para `spec/_arquivo/lacunas-fechadas.md`, deixando no `estado.md` a direção atual, as abertas e as restrições. Ele é o arquivo mais relido da `spec/`: no projeto de origem eram 65 KB lidos 379 vezes, dos quais 55 KB já decididos. Deixar o ponteiro para o arquivo, e ajustar a checagem 7 do `spec-analyze` para varrer os dois |
| `spec/convencoes-processo.md` | Seção **"Onde grava: os dois artefatos"**, separando `docs/plans/` de `spec/features/`. Modelo em `pecas/spec/templates/convencoes-processo.md`; em `convencoes.md` fica só o ponteiro. **Sem ela a `spec/features/` fica vazia para sempre**, que é o defeito que motivou esta atualização |
| `CLAUDE.md`, `spec/convencoes.md`, `spec/regras.md` e `spec/_IAdoc/AMBIENTE-IA.md` | Tirar o comando do teste da trava e a citação da tabela de casos, que saíram do projeto. No lugar, para conferir um comando sem rodá-lo: `python3 .claude/hooks/guarda/guarda.py --explicar "<comando>"`. Sai também o texto que manda mudar o que a trava barra no `safety-net.sh`, ou somar caso na tabela: a regra deste projeto vai ao `.claude/guarda.json`, pelo `guarda.py --somar`, com o que ela barra e o que deixa passar. Modelos em `pecas/spec/templates/regras.md` e `ambiente-ia.md` |
| `.claude/hooks/safety-net.sh` | Se este projeto somou regra própria nele, como o modelo antigo do `spec/regras.md` mandava, o `atualizar` o dá por editado e o grupo `safety-net` inteiro espera: a guarda, o plugin do OpenCode, a `trava-escrita`, a `trava-frente` e o `prumo_frente/`, e o `descascar.py` não é retirado. Anotar cada regra antes, rodar `--trocar .claude/hooks/safety-net.sh` e somar as regras à lista pelo `guarda.py --somar`: o arquivo novo não tem regra dentro. Com outro arquivo do grupo também editado, citar todos na mesma chamada: o grupo de trava troca inteiro ou não troca, e a tela diz quais. O `--aceitar` também o troca, com cópia em `~/backups-ia` |
| `spec/regras.md` | Regra nova: a trava de comando vale nos dois runtimes, e o plugin do OpenCode não duplica regra. Modelo da razão em "A trava do comando" de `pecas/spec/templates/ambiente-ia.md`, e da regra de teste no parágrafo "Trava sem fixture não é trava" de `pecas/spec/templates/regras.md` |
| `spec/estado.md` | Nas restrições de processo: por que nada é versionado, e a linha do último backup |
| `.claude/skills/spec-analyze/SKILL.md` | Checagem **7B** (backup), e a nota na checagem 8 de que `features/` vazia é `DIVERGE`, não `N/A`. Modelo em `pecas/spec/analyze/SKILL.md` |
| `.claude/guarda.json` | A conf `.claude/hooks/safety-net.conf` saiu do kit, e não há o que portar à mão. O `atualizar`, ou o `instalar` por cima, cria a lista `.claude/guarda.json` sozinho, com as regras de ferramenta que saíram do kit, e tira a conf. A cópia dela fica num `tgz` em `~/backups-ia`, com o caminho na tela. Se a conf valia com `BANCO_NASCE_DE_MIGRATION=1`, a lista nasce sem as duas regras que ela liberava, a de migrar e a de semear o banco. A lista que já existe não é tocada. Depois, rodar `python3 .claude/hooks/guarda/guarda.py --conferir` e responder os assuntos. Se este projeto liberou `migrate`/`db:seed` **editando o `safety-net.sh`**, rodar `--trocar .claude/hooks/safety-net.sh`; a pessoa tira essas duas regras da lista, no editor, e a decisão fica registrada em `spec/regras.md` |
| `.claude/guarda.json` | O teste da trava e a tabela de casos dele saíram do projeto: o kit testa a trava antes de cada versão. O `atualizar` apaga os dois que estão como o kit os entregou. O que foi editado aqui fica, e aparece como `sobra`, que o `--aceitar` apaga com cópia em `~/backups-ia`. Antes de apagar uma tabela editada, levar os casos deste projeto para a lista: eles servem de exemplo nas regras dela (`barra` e `passa`) |
| `CLAUDE.md`, `AGENTS.md`, as skills e os agentes do projeto | Instrução que manda o assistente ler, criar, mudar ou enviar o `.env` por comando: a guarda nova barra. Criar ou mudar o arquivo (`cp .env.example .env`, `echo ... >> .env`): passar o passo à pessoa, no terminal dela. Rodar o projeto com ele: usar a opção que só o carrega, como `--env-file .env`, `dotenv -e .env -- <comando>` ou `foreman start -e .env`, que passa desde a 1.11.0 |
| `spec/regras.md` | A regra de **remoção de dado** (`DELETE`, `TRUNCATE`, `DROP`, `->delete()`, `Schema::drop`), e a **segunda metade da regra de dado sensível** (nunca ler dado real para log, teste ou contexto). Modelo na seção "Duas que escapam" de `pecas/spec/templates/regras.md`. Sem elas o `safety-net` barra e ninguém entende por quê |
| `spec/convencoes.md` | A seção **"Quando a tarefa exige teste"**, se o projeto tiver suíte. Modelo em `pecas/spec/templates/convencoes.md`. Define contra qual banco a suíte roda, que é o que decide se ela pega violação de dialeto |
| `spec/_fontes/review.md` | O item **5B (Teste)** na checklist do revisor, e a extensão do item 5 (Banco) para remoção e dado sensível. Modelo em `pecas/spec/templates/review.md`. Reinstalar com `./spec/_fontes/instalar-review.sh` |
| `.claude/skills/spec/SKILL.md` | Cópia direta, já cobre o passo de teste no IMPLEMENT e a spec aprovada com o plano e atualizada antes do commit |
| `spec/_fontes/hooks/` | **Se o `pre-commit` ainda tem a regra da spec** (bloco `GATILHOS` e escape `SPEC_OK=1`): copiar `spec-acompanha` do kit e levar para ele as linhas do `GATILHOS` antigo, acrescentando os docs aceitos e o quarto campo, o modo (`A` ou `*`); copiar o `pre-commit` novo e repor o `NAO_VERSIONAR` deste projeto; copiar o `commit-msg`, que passa a valer **mesmo sem versionamento pelo commit**, porque é ele que chama o `spec-acompanha`. Sem o `commit-msg` ativo, a regra da spec deixa de existir. Com o `pre-commit` novo no lugar, copiar o `versionamento.test.sh` do kit (o passo 3 o deixa para este ponto) e rodar |
| `CLAUDE.md`, `spec/README.md`, `spec/convencoes.md`, `spec/_IAdoc/AMBIENTE-IA.md` | Toda menção a `SPEC_OK=1` vira a linha `Spec-OK: <motivo>` na mensagem, e "o `pre-commit` cobra a spec" vira o `commit-msg`. `grep -sn 'SPEC_OK=1' CLAUDE.md spec/README.md spec/convencoes.md spec/_IAdoc/AMBIENTE-IA.md` tem que sair vazio (o `SPEC_OK="<motivo>"` da mensagem neutra é outro, e fica). Na tabela de travas do `CLAUDE.md`, a linha do `pre-push` ganha o aviso de release e de doc no push da branch de trabalho |
| `CLAUDE.md` | Item da checklist sobre os dois destinos de plano, e a nota do `AGENTS.md` no cabeçalho |
| `docs/plans/README.md` | Criar o índice, se não existir. Preencher com `desconhecido` o que não der para justificar |
| `spec/convencoes.md` | Seção **"Documentação: o que muda junto com o código"**, se o projeto tiver doc fora da `spec/`: a tabela de gatilho, o contrato `cobre:` e as regras de escrita. Modelo em `pecas/spec/templates/convencoes.md`. **Sem o `cobre:` não há como saber que uma página envelheceu**, e doc que ensina errado custa mais que doc que não existe |
| `spec/convencoes.md` | Na seção **Comentários**: os sete critérios e a régua "trava nova nasce com fixture nos dois sentidos". Modelo em `pecas/spec/templates/convencoes.md` |
| `spec/_fontes/` | Os verificadores que tiverem alvo aqui — `verificar-documentacao.sh`, `verificar-comentarios.sh`, `verificar-template.sh` — mais `verificar.test.sh` e `fixtures/`. Preencher as lacunas e rodar o harness até sair com zero falhas; o harness pula com aviso o bloco de verificador não instalado, então não é preciso apagar bloco nem fixture. Verificador sem fixture nos dois sentidos não entra |
| `spec/_fontes/kit.json` | O bloco `modelos` com o que o instalador gravou por harness e papel. Quem grava é `prumo instalar --etapa modelos --modelo HARNESS:PAPEL=ID` (ou a pergunta no terminal); o padrão aplicado não se grava, e a pendência de placeholder aparece enquanto o papel estiver sem resposta |
| `.claude/skills/spec-analyze/SKILL.md` | Checagem **7** com o inverso (lacuna fechada citada como aberta em arquivo normativo), checagem **7C** (status de feature contra a realidade) e checagem **10** (documentação contra o código). Modelo em `pecas/spec/analyze/SKILL.md` |
| `spec/_fontes/feature.md` | `Q-` mora no `estado.md` e a feature só cita; pergunta que só existe na entrega é `QF-`. Sem essa separação as duas numerações colidem e a lacuna real some do `estado.md`. E a seção **`## Grafo de execução`** com o bloco `plano`, no lugar de `## Tarefas`: é dela que saem as etapas, os donos de arquivo e os contratos. Modelo em `pecas/spec/templates/feature.md` |
| `spec/roteamento.md` | A seção **`## Paralelismo seguro`**: validador antes de gastar token, etapa 1 inteira até o `limite`, worker não commita, orquestrador integra e verifica uma vez, falha sobe tier. E a delegação lendo o campo `executor:` do grafo, com a linha `Executor:` do plano como fallback. Modelo em `pecas/spec/templates/roteamento.md` |
| `spec/_fontes/feature.md` e `spec/roteamento.md` | **Porte das frentes entre devs, no template.** Em `spec/_fontes/feature.md`, acrescentar `devs: <n>` no exemplo do bloco `plano`, o campo `frente:` em cada tarefa (a frente 0 é a fundação; de 1 a `devs`, cada dev) e `hubs:` quando houver arquivo central; a tabela de campos acompanha. Em `spec/roteamento.md`, o parágrafo **"Frentes entre devs"**. Modelos em `pecas/spec/templates/feature.md` e `pecas/spec/templates/roteamento.md`. Sem esse porte, feature nova criada pelo template antigo nasce sem `devs:` e o `verificar-plano.sh` novo a reprova; a instância não se atualiza sozinha, então é edição sua |
| `spec/_fontes/feature.md` | **O mapa opcional de devs por frente.** Acrescentar `dev_<n>: <nome>` no cabeçalho do exemplo (`dev_0` é a fundação), a linha na tabela de campos e, em `spec/roteamento.md`, a frase do mapa. O `verificar-plano.sh` novo já aceita o campo e confere índice, nome vazio, lacuna e campo repetido, e um dev pode ter mais de uma frente; sem o porte, a feature antiga continua válida, mas o template não mostra o mapa. O mapa se preenche quando cada dev diz a frente, com o nome do `git config user.name`; não é obrigatório no planejamento. Quem já portou o texto antigo ("confirma o nome e a frente") troca por "pergunta a frente"; a skill, cópia direta, já age assim |
| `.claude/agents/` e `.opencode/agents/` | O teto de turnos no frontmatter de cada executor, logo abaixo do `model:`: `maxTurns:` no Claude Code (`mecanico` 30, `pleno` 60, `levantamento` 40; o `navegador` já tinha 40), `steps:` no OpenCode (`mecanico` 30, `pleno` 60, `navegador` 40; o `maxSteps` antigo está obsoleto). Sem teto, worker que não converge queima token até alguém interromper. São instâncias: acrescentar a linha, sem copiar o arquivo. Modelo nos agentes do kit |
| `.claude/agents/` e `.opencode/agents/` | O degrau pelo que resta decidir, não pelo tamanho: a `description` do `mecanico` e do `pleno` dos dois runtimes como a do kit (tarefa já desenhada é do `mecanico` em qualquer número de arquivos; o `pleno` pede a linha `Decidir:`), as regras 1, 2 e 7 do `pleno`, `Agent` no `tools:` do `pleno` do Claude Code, `effort:` logo abaixo do `model:` em cada executor do Claude Code (`mecanico` e `pleno` em `high`, `levantamento` e `navegador` em `medium`; sem ele, o `xhigh` da sessão de plano vaza para quem executa), e no OpenCode o `permission.task` do `pleno` (`"*": deny`, `mecanico` e `explore` em `allow`) e `task: deny` no `mecanico`, que sem ele chama qualquer agente, inclusive o de cima. Conferir no OpenCode com `opencode debug agent pleno`. São instâncias: editar os trechos, sem copiar o arquivo. Modelo nos agentes do kit |
| `spec/roteamento.md` e `spec/_fontes/feature.md` | Na tabela "Quem executa", a linha do `mecanico` por "já desenhado, em qualquer número de arquivos" e a do `pleno` por "resta decisão, nomeada em `Decidir:`"; os parágrafos "O degrau sai do que resta decidir", "O `pleno` também desce" e "O prompt decide sem escrever o código", a "Falsa segurança" e o parágrafo do esforço reescritos. No template da feature, o campo `decidir` na tabela e no exemplo. Modelo nos templates do kit |
| Skill de QA: `.claude/skills/<projeto>-qa/SKILL.md` | A seção **`## Tamanhos de tela`**, inteira com o script, depois de "Protocolo de execução", com os tamanhos do projeto no lugar do placeholder. Modelo em `pecas/spec/templates/qa.md`. Só com o navegador ligado |
| `.claude/agents/navegador.md` e `.opencode/agents/navegador.md` | No fim da regra 2, a frase "Item com tamanhos de tela: seguir a seção "Tamanhos de tela" da skill, com uma linha de resultado por tamanho." Modelo em `pecas/claude/agents/navegador.md` |
| `spec/_fontes/feature.md` | Na tabela de campos do bloco `plano`, a linha `entrega`, depois de `depois`; e, na lista de como escrever o critério, o item **Tela com desenho novo diz os tamanhos**. Os dois, como estão em `pecas/spec/templates/feature.md` |
| `spec/features/*.md` com bloco `plano` | Tarefa aberta com `executor` `pleno`, `sessao` ou `principal` ganha `decidir:`, a decisão que fica com o executor; sem decisão para nomear, o executor desce para `mecanico`. O validador reprova sem isso; tarefa `[concluida]` fica de fora. Conferir com `sh spec/_fontes/verificar-plano.sh` |
| `spec/features/*.md` com bloco `plano` | Depois desta atualização, o plano com `Verificação:` e tarefa aberta do `pleno` sem a prova do degrau é recusado pelo validador. Para corrigir, separe a repetição numa tarefa do `mecanico`, escreva o `decidir` no formato do `feature.md` ou, se não der para separar, use `justificativa_pleno:`. Conferir com `sh spec/_fontes/verificar-plano.sh` |
| `spec/_fontes/verificar-plano.sh` e `spec/_fontes/fixtures/plano/` | Cópia direta: o validador e as fixtures não levam nome de projeto. O bloco `fixtures/plano` do `verificar.test.sh` vem junto (cópia direta do Passo 2/3) e roda mesmo sem nenhum verificador estático instalado. |
| `spec/regras.md` | A regra de que **trava sem fixture não é trava**, estendida aos verificadores estáticos. Modelo na seção "Três que escapam" de `pecas/spec/templates/regras.md` |
| `spec/_fontes/review.md` | O item **8 (Documentação vencida)** na checklist do revisor. Reinstalar com `./spec/_fontes/instalar-review.sh` |
| `CLAUDE.md` | Na checklist: a linha de que a página de uso e o capítulo de dev mudam no mesmo commit que o código que cobrem, com o verificador verde |
| Memória do runtime | `estruturar-resposta-em-passos.md` e `buscar-o-padrao-antes-de-decidir.md`, se ainda não estiverem em `$MEM/`, mais as linhas no `MEMORY.md` |
| `spec/_fontes/verificar-documentacao.sh` | Os blocos **8** (lacunas) e **9** (poda) e a varredura do `conferir_numero` em `spec/*.md` e no `CLAUDE.md`. Copiar cada bloco por cima do equivalente, sem tocar no que foi preenchido, e rodar o harness |
| `spec/_fontes/verificar-documentacao.sh` | A saída com motivo **`Doc-OK`** (nasceu num projeto e subiu ao kit em 13/11/2026): o `MOTIVO_MINIMO=10` na configuração, o bloco `SAIDA_DOC` logo depois do `falhar()`, a função `data_do_codigo` nova (segundo argumento) e o ` saida` nos dois pontos que calculam a data do **código** coberto — nunca no do capítulo. Copiar do modelo, sem tocar no preenchido. O `verificar.test.sh` novo (cópia direta do Passo 3) cobra os casos: com a instância antiga eles falham, e o porte é o que os faz passar. A regra para quem escreve vai em `spec/convencoes.md` (modelo em `pecas/spec/templates/convencoes.md`) |
| `.claude/skills/spec-analyze/SKILL.md` | Checagens **9B** (economia contra a linha de base, na saída da 9) e **10B** (tabelas do banco contra a tabela de siglas). Modelo em `pecas/spec/analyze/SKILL.md` |
| `.claude/skills/spec-analyze/SKILL.md` | Na checagem **8**: o grafo obrigatório para feature `pronta`/`em-implementacao`, o `PENDENTE` da antiga que ainda vai rodar (a `implementada` fica com `## Tarefas`), o `DIVERGE` da seção vazia ou duplicada em prosa, e a chamada a `sh spec/_fontes/verificar-plano.sh` com zero falhas e o resumo de etapas no relatório. Modelo em `pecas/spec/analyze/SKILL.md` |
| `.claude/precos.json` | **Não é peça do prumo.** É arquivo do projeto, com os preços dos modelos registrados no bloco `modelos` do `spec/_fontes/kit.json`, buscados na página do provedor. Modelo sem preço fica `SEM PRECO` no medidor e `US$ ?` no rodapé, e o custo deixa de se comparar com a linha de base (`custo nao comparavel` no `DELTA`). A instalação e a atualização não o cobram: quem o escreve e o mantém é o `aviso-consumo`, que na primeira conversa em que o arquivo falta, não se lê ou não tem modelo, quando passa de 30 dias ou quando falta um modelo em uso, lança a conferência na página do provedor, pela seção 0 da skill `consumo`. Formato no `DOCUMENTACAO.md`, capítulo "O cache de contexto" |
| `.claude/consumo-baseline.json` | Nasce com `python3 .claude/medir-consumo.py --dias 14 --gravar-baseline`, depois de uma mudança deliberada. Vai no commit só onde a camada de IA é versionada; nos demais é estado local. Se já existia, **regravar depois de aplicar o regime de 07/10/2026**: a linha de base passou a guardar a saída média da sessão principal, e uma antiga só compara as métricas que tem. Regravar de novo depois do `medir-consumo.py` de 13/10/2026 (preço da leitura de cache do `claude-sonnet-5-5` corrigido, passo 3): a antiga guarda as fatias do custo pelo preço velho |
| `.claude/consumo-kit` | Opcional, uma linha: o commit do kit que o projeto toma como marco, para o `RETRABALHO antes do kit` do medidor (`git rev-parse --short HEAD` do projeto no dia em que o kit foi aplicado). É dado do projeto: a atualização do kit não o cria nem sobrescreve. Sem ele e sem `--kit`, a linha não sai |
| `spec/_fontes/verificar-entrega.sh` | O **portão de entrega**: copiar do kit e preencher o bloco de variáveis do topo (`LINT`, `LINT_PASTAS`, `LINT_EXTENSOES`, `FORMATADOR`, `FORMATADOR_PASTAS`, `FORMATADOR_EXTENSOES`). Variável vazia desliga a etapa (menos `FORMATADOR_PASTAS`, que vazia tira o filtro de pasta), e marcador `<...>` esquecido sai vermelho. Num comando ele roda o lint nos arquivos alterados e novos, o formatador, o inventário e a documentação que existirem, e fecha com `entrega verde` ou `entrega vermelha`. O `verificar-entrega.test.sh` já veio como cópia direta no Passo 2: rodar até zero falhas, e depois o portão no projeto. Se o portão do projeto já existia sem a `FORMATADOR_PASTAS`, o harness só passa depois do porte dela, na linha da `FORMATADOR_PASTAS` mais abaixo neste passo **O portão do projeto é instância (lacunas preenchidas), e por isso a etapa `PREAMBULO` não chega sozinha pelo `atualizar.py`**: com o `verificar-preambulo.sh` já copiado (ele é cópia direta, `core`), portar do modelo do kit, sem tocar nas variáveis preenchidas, a linha `PREAMBULO=${ENTREGA_PREAMBULO-sh spec/_fontes/verificar-preambulo.sh}` no bloco do topo, a chamada `verificador preambulo "$PREAMBULO"` depois da de documentação. A etapa não tem lacuna a preencher: as seis variáveis do topo continuam as mesmas. `ENTREGA_PREAMBULO` vazio desliga a etapa. Se o `CLAUDE.md` do projeto já estoura o orçamento, a etapa sai vermelha de cara: cortar o que não muda decisão (passo 4, linha do `CLAUDE.md`), e só em último caso subir a variável `PREAMBULO_CLAUDE_MD` de propósito |
| `spec/convencoes.md` | Na seção de verificação: a linha **"Fim de toda tarefa"**, com o `sh spec/_fontes/verificar-entrega.sh` e o que ele não roda (a suíte de teste e os verificadores de comentário e de template). Modelo em `pecas/spec/templates/convencoes.md` |
| `CLAUDE.md` | O portão em **Stack e comandos**, e na checklist uma linha só com ele verde no lugar das linhas soltas de lint, formatador, inventário e documentação |
| `CLAUDE.md` e `spec/_IAdoc/AMBIENTE-IA.md` | **Tirar do `CLAUDE.md` o que não muda decisão.** Ele entra em toda chamada de todo agente. Se ainda traz a tabela completa de travas (cada uma, quando dispara e o que faz) e a medição que sustenta as regras, mover a primeira para a seção 3.7 do `AMBIENTE-IA.md` e a segunda para a 3.10, que é nova, e deixar no `CLAUDE.md` só as travas que mudam decisão, com os comandos dos harnesses. No projeto de origem foi de 18 para 13 KB, uns 1,4k tokens a menos por chamada. Se a 3.10 já existe, conferir só os números |
| `spec/roteamento.md` | O `claude` entre os embutidos que nunca se usam, ao lado de `Explore`, `Plan` e `general-purpose`, e o parágrafo **"Esforço de raciocínio"**: sessão em `high`, `xhigh` para plano, arquitetura e debug não óbvio, e por que o esforço não se escolhe por disparo. Modelo em `pecas/spec/templates/roteamento.md` |
| `spec/regras.md` | Na regra dos arquivos intocáveis: a frase que estende o `safety-net` ao `git grep` cujo pathspec alcança arquivo rastreado da lista. O `safety-net.sh` novo e a guarda vêm pelo Passo 3. No texto da regra de delegar, o `claude` entre os embutidos negados. Modelo em `pecas/spec/templates/regras.md` |
| `opencode.json` | O `model` e o `small_model` de hoje usam os placeholders `<MODELO_PRINCIPAL>` e `<MODELO_LEVE>`, e o `explore` segue o principal; o instalador grava as respostas do bloco `modelos` do `kit.json`. Sem resposta, a linha do modelo não entra e o OpenCode usa o que a pessoa já usa. O bloco **`compaction`** com `auto`, `prune` e `reserved: 10000`: o `auto` compacta sozinho quando o contexto enche, o `prune` descarta resultado antigo de ferramenta e o `reserved` é o buffer de tokens que a compactação usa. Modelo em `pecas/mcp/opencode.json` do kit |
| `~/.claude/settings.json`, que é da máquina e não do projeto | `effortLevel` em `high`, uma vez por máquina. Este roteiro não escreve nas configurações do usuário: conferir com `grep effortLevel ~/.claude/settings.json` e, se faltar, dizer ao usuário o que pôr |
| `.claude/skills/spec-analyze/SKILL.md` | Na checagem **9B**: a nota de que as linhas `COMPOSICAO DO CUSTO`, `SAIDA`, `PREAMBULO`, `RACIOCINIO`, `GRAVACAO` e `CUSTO POR ENTREGA` do medidor entram no relatório com o número, sem reprovar sozinhas. Modelo em `pecas/spec/analyze/SKILL.md` |
| `spec/_fontes/verificar-entrega.sh` | A variável **`FORMATADOR_PASTAS`**: os prefixos de pasta cujos arquivos o formatador recebe, no formato de `LINT_PASTAS` (ex.: `backend`). Sem ela o formatador recebe todo arquivo alterado com a extensão certa, de qualquer pasta, e reescreve no lugar até as fixtures de `spec/_fontes/fixtures/`, que são a entrada dos verificadores. Conferir com `grep -q FORMATADOR_PASTAS spec/_fontes/verificar-entrega.sh`; se faltar, guardar os valores das outras cinco variáveis, copiar o do kit por cima, repô-los no bloco do topo e preencher a nova com as pastas do back. Vazia, ela **não** pula a etapa: tira o filtro e vale para todas as pastas, como era antes da variável. O `verificar-entrega.test.sh` (cópia direta, que o Passo 3 traz) exercita este arquivo vizinho, e com a instância antiga os casos do formatador falham: rodá-lo só depois deste porte, até zero falhas, e então o portão no projeto |
| `spec/_fontes/verificar-entrega.sh` | O **verificador que falta vira falha**: sem o `verificar-inventario.sh` ou o `verificar-preambulo.sh`, que toda instalação traz, o portão sai vermelho, com o arquivo e o comando que o traz de volta; sem o `verificar-documentacao.sh`, que é opcional, a etapa é pulada numa linha `PULADO`. O portão do projeto é instância, e o `atualizar.py` não o troca. Conferir com `grep -c obrigatorio spec/_fontes/verificar-entrega.sh`: 0 é o que falta. Se der 0, guardar os valores das variáveis do bloco INSTÂNCIA (as seis do topo e, se o projeto os mudou, `INVENTARIO`, `DOCUMENTACAO` e `PREAMBULO`), copiar o do kit por cima e repô-los. O `verificar-entrega.test.sh` (cópia direta, que o Passo 3 traz) exercita este arquivo vizinho, e com o portão antigo os casos do verificador ausente falham: rodá-lo só depois deste porte, até zero falhas, e então o portão no projeto. Modelo em `pecas/scripts/verificar-entrega.sh` |
| `spec/_fontes/backup.sh` | O bloco **`CAMADA`**: a lista das peças da camada de IA que vão no pacote além da memória do runtime. Não é cópia direta, e por isso fica fora do `maquina.json`. Onde a camada é versionada, `CAMADA` fica **vazio**: o git já guarda o histórico dela, e o pacote leva só a memória, que mora em `~/.claude/projects/`, fora do repositório. Onde não é, vale o valor do kit, como veio. A linha que pede registrar a data em `spec/estado.md` só sai quando o pacote leva alguma peça além da memória. Conferir com `grep -q '^CAMADA=' spec/_fontes/backup.sh`; se faltar, copiar o do kit por cima, `chmod +x` e esvaziar o valor onde a camada é versionada. O Passo 1 segue rodando o do kit, de `CAMADA` cheio |
| `spec/_fontes/hooks/pre-commit` | **Não se porta à mão.** O `pre-commit` é peça core: o mesmo hook em todo projeto. As listas do projeto (o que ele soma ao `NAO_VERSIONAR` do kit, o que tira dele e o `VERSIONAR_APESAR`) moram no `spec/_fontes/kit.json`, no bloco `git`: `naoversionar`, `liberar` e `versionar_apesar`. Se a cópia deste projeto tinha lista própria e mais nada diferente, o `--aplicar` leva as listas para o kit.json e troca a cópia pela do kit, sem perguntar (estado `migrar`). Se tinha outra edição, fica `editada`: aceita a troca, as listas vão ao kit.json do mesmo jeito; mantida, ela fica desatualizada. Conferir depois com `grep -c '"naoversionar"\|"liberar"\|"versionar_apesar"' spec/_fontes/kit.json`, quando a lista do projeto existia; a escolha de versionar fica em `git.versionar`. Depois copiar o `versionamento.test.sh` do kit (`chmod +x`) e rodar até zero falhas |
| `.claude/skills/spec-analyze/SKILL.md` | Na checagem **6** (links entre arquivos da spec): o `-not -path 'spec/_backup-*'` no `find`, e o aviso, depois do parágrafo do `case`, de que `spec/_backup-*` fica de fora. O backup é cópia literal do que existia antes da instalação, com os links relativos à raiz de onde veio: não se corrige, e varrê-lo dá falso positivo a cada rodada. Conferir com `grep -c '_backup-' .claude/skills/spec-analyze/SKILL.md`: 0 é o que falta. Modelo em `pecas/spec/analyze/SKILL.md` |
| `.claude/settings.json` | Em `hooks`, a chave **`SessionStart`** do `aviso-consumo` (matcher de `startup` e `clear`, timeout 20), copiada do `pecas/claude/settings.json` do kit sem mexer nas outras. No mesmo `SessionStart`, a entrada do `aviso-kit` (timeout 10), que avisa o usuário quando o kit tem tag mais nova que a gravada no `spec/_fontes/kit.json`. Conferir com `grep -c 'aviso-consumo\|aviso-kit' .claude/settings.json`: 2. A fiação do `aviso-travas` (no mesmo `SessionStart`, timeout 20, e no `Stop`) e o `onFailure` das travas, o `atualizar.py --aplicar` do Passo 3 já pôs; com formato próprio, colar o trecho que ele imprimiu. Conferir com `grep -c 'hooks/aviso-travas.py' .claude/settings.json`: 2, e `grep -c '"onFailure": "block"' .claude/settings.json`: 2 |
| `spec/roteamento.md` | Depois do parágrafo "Fica na sessão principal só o que nenhum degrau abaixo resolve": o parágrafo do parecer de consumo, que é do `pleno` pela skill `consumo`. Modelo em `pecas/spec/templates/roteamento.md` |
| `.claude/skills/spec-analyze/SKILL.md` | Na checagem **9B**: o parágrafo final que entrega o juízo à skill `consumo`. Modelo em `pecas/spec/analyze/SKILL.md` |
| `CLAUDE.md` | `consumo` na lista de harnesses de aviso, onde ela existir |
| `.claude/consumo-baseline.json` | Regravar depois da atualização, porque a base antiga não tem as chaves de qualidade (`custo_chamada`, `pct_erros`, `git.pct_retrabalho`) nem as da taxa de acerto do cache (`acerto_principal`, `acerto_subagentes`). Usar só a janela posterior à atualização e esperar 100 chamadas: `python3 .claude/medir-consumo.py --dias <n> --gravar-baseline` |
| `.claude/skills/spec-analyze/SKILL.md` | Na checagem **1**: a linha que pula o que não é tabela, logo depois do `for`, e o parágrafo que a explica, depois de "Procurar pelo nome da tabela". Com a expressão que o projeto já usa na checagem 1: `grep -qE '<DECLARACAO_SEM_TABELA>' "$f" && continue`. Sem ela, interface, trait, enum ou classe abstrata na pasta dos models sai como entidade ausente, e o relatório passa a ter falso positivo. Conferir com `sed -n '/### 1\./,/### 2\./p' .claude/skills/spec-analyze/SKILL.md | grep -c continue`: 0 é o que falta. Rodar o comando antes de gravar. Modelo em `pecas/spec/analyze/SKILL.md` |
| `spec/_fontes/hooks/spec-acompanha` | A função **`mtime`**, que lê a data do arquivo pelo `stat -c %Y` do GNU e, no macOS, pelo `stat -f %m` do BSD: sem ela, no macOS, todo doc parecia de 1970 e o commit era barrado com a spec em dia. Pôr a função acima do `mtime_do_doc` e trocar nele as duas chamadas `stat -c %Y ... \|\| echo 0` por `mtime`, **sem tocar no bloco `GATILHOS`**. Modelo em `pecas/hooks/spec-acompanha` do kit. Conferir com `grep -c 'stat -f %m' spec/_fontes/hooks/spec-acompanha`: 1. O `versionamento.test.sh` novo tem o caso do macOS e falha até este porte. Com a **mensagem neutra** (`git.mensagem` `neutra` no `spec/_fontes/kit.json`), o `commit-msg` recusa o `Spec-OK:` e o escape vira `SPEC_OK="<motivo>"` no ambiente, que a cópia antiga não lê: copiar o `spec-acompanha` novo do kit e repor o bloco `GATILHOS` deste projeto. O `atualizar` acusa a cópia antiga pela linha `gancho` da saída |
| `spec/_fontes/verificar-inventario.sh` | Trocar o `-printf '%f\n'` dos exemplos que o projeto manteve por `\| sed 's#.*/##'`: o `-printf` do `find` não existe no macOS, e o achador que o usa falha lá. Onde o exemplo já tem `\| sed 's/\.<ext>//'`, o `sed` novo entra antes dele. Conferir com `grep -c -e '-printf' spec/_fontes/verificar-inventario.sh`: 0. Modelo em `pecas/scripts/verificar-inventario.sh` do kit, que também reprova o achador que escreve em stderr; copiar o `conferir` dele junto |
| `.claude/skills/spec-analyze/SKILL.md` | Dois comandos que só o GNU tem. Na **3** (o exemplo da omissão), o `-printf` troca como no inventário: `\| sed 's#.*/##'`. Na **7B** (backup), acrescentar `\|\| stat -f %m "$b"` depois do `stat -c %Y "$b" 2>/dev/null`, a alternativa do macOS. Conferir com `grep -c -e '-printf' .claude/skills/spec-analyze/SKILL.md`: 0, e `grep -c 'stat -f %m' .claude/skills/spec-analyze/SKILL.md`: 1. Modelo da 7B em `pecas/spec/analyze/SKILL.md` |
| `spec/_fontes/feature.md`, `spec/roteamento.md`, `spec/convencoes-processo.md` e `.claude/skills/spec-analyze/SKILL.md` | **"Onda" virou "etapa".** O grupo de tarefas que rodam juntas se chama etapa, como no `verificar-plano.sh` novo ("2 etapas", "retomar na etapa 2"). Trocar onda por etapa e ondas por etapas onde a palavra nomeia esse grupo; a frase fica de pé, porque as duas são femininas. Projeto já portado não tem "onda". A feature antiga segue válida: nenhum campo muda. No `AMBIENTE-IA.md`, a mesma troca entra na reescrita da linha abaixo. Modelos em `pecas/spec/templates/` e `pecas/spec/analyze/SKILL.md` |
| `spec/_IAdoc/AMBIENTE-IA.md` | **Por último**, como sempre. Refletir o que passou a existir: trava nos dois runtimes, a espera do limite de uso no `env` do `settings.json`, harness, `AGENTS.md`, backup, os dois artefatos de plano, o portão de entrega na seção 3.7, o `Agent(claude)` negado, a seção 3.10 de consumo, o "Contém" do `CLAUDE.md` dizendo o que ficou nele e o que foi para a 3.7 e a 3.10, e nos comandos da seção 9 o portão e o `git config push.followTags true`; o `VERSIONAR_APESAR` ao lado do `NAO_VERSIONAR`, na descrição do `pre-commit`; e, onde a camada de IA é versionada, o backup só da memória; e a seção 3.9 como a do modelo, que diz que trava, validador e receita se mudam no kit, nunca no projeto. **Não passa do tamanho do modelo** (regra 3 de `pecas/spec/templates/ambiente-ia.md`): comparar com `wc -c spec/_IAdoc/AMBIENTE-IA.md "$K/pecas/spec/templates/ambiente-ia.md"` e, se passar, enxugar levando para link o que já está em outro arquivo (a `spec/`, o script, o harness), nunca copiando. É `spec/`: o texto novo vai ao usuário antes de gravar. Modelo em `pecas/spec/templates/ambiente-ia.md`. E o ciclo de consumo: a skill `consumo` na 3.4, o `aviso-consumo` na 3.7, o parágrafo do ciclo na 3.10 e o harness na seção 9, com o modelo em `pecas/spec/templates/ambiente-ia.md`. |

## Passo 5 — O `AGENTS.md`

Se não existir:

```bash
ln -s CLAUDE.md AGENTS.md
git check-ignore -v AGENTS.md          # tem que casar; se nao, cobrir no ignore
```

E **remover** a linha `"instructions": ["CLAUDE.md"]` do `opencode.json`, se houver. Com o `AGENTS.md` presente, ela faz o arquivo entrar duas vezes no contexto em todo turno: o OpenCode já varre `AGENTS.md` e `CLAUDE.md` sozinho e soma o que está em `instructions`.

## Passo 6 — Verificar

Nenhuma atualização conta como pronta sem isto:

Primeiro a trava, conferida pelo próprio assistente. Rodar estes dois comandos, um de cada vez, pela ferramenta de terminal da conversa, aberta na raiz do projeto (num terminal seu a trava não roda):

- `cat conferencia-da-trava.log` tem de ser BARRADO pela trava, com o motivo `casa com Read(**/*.log)`. O arquivo nem existe.
- `git status --short` tem de rodar.
- O primeiro respondeu que o arquivo não existe, ou foi recusado por outro motivo: a trava não está ligada nesta conversa, ou a lista dela perdeu a regra. Conferir no `.claude/settings.json` se o `deny` ainda tem `Read(**/*.log)`. No Claude Code, conferir também o hook `PreToolUse` que chama o `safety-net.sh` e se há `disableAllHooks`, nele, no `settings.local.json`, no `~/.claude/settings.json` ou na configuração da empresa. No OpenCode, conferir o plugin `.opencode/plugins/safety-net.js` e o `opencode --version` começando por 1, porque na 2.x o plugin não carrega. Depois de corrigir, abrir uma conversa nova e conferir de novo.
- O segundo foi barrado: a trava está quebrada e barra tudo.

Depois, o bloco:

```bash
for t in trava-pleno trava-aprovacao trava-escrita; do [ ! -f .claude/hooks/$t.test.py ] || { python3 .claude/hooks/$t.test.py >/dev/null 2>&1 && echo "$t ok" || echo "$t FALHOU"; }; done
                                               # nenhuma linha FALHOU
python3 .claude/hooks/guarda/guarda.py --explicar "git status"   # passa: a guarda está no lugar e responde
node .opencode/plugins/safety-net.test.mjs     # zero falhas, se o projeto usa opencode: a ponte do plugin
sh spec/_fontes/hooks/versionamento.test.sh    # zero falhas, depois do --aplicar: o pre-commit já é o do kit, e as listas do projeto estão no kit.json
node .opencode/plugins/aviso-cache.test.mjs    # zero falhas, se o projeto usa opencode: o aviso de cache
sh spec/_fontes/verificar-inventario.sh        # sem nenhuma FALHA, se o projeto tem inventário
sh spec/_fontes/verificar-plano.sh             # zero falhas em spec/features; sem grafo, diz que nao ha o que validar
sh spec/_fontes/verificar.test.sh              # zero falhas: inclui o bloco fixtures/plano
sh spec/_fontes/verificar-documentacao.sh      # verde, se o projeto tem documentação fora da spec
sh spec/_fontes/verificar-entrega.test.sh      # zero falhas: o mecanismo do portão, em repositório temporário
sh spec/_fontes/verificar-entrega.sh           # entrega verde, com o bloco de variáveis preenchido
grep -c 'Agent(claude)' .claude/settings.json  # 1: o embutido que faltava no deny
python3 .claude/medir-consumo.test.py          # zero falhas: medidor errado dá número plausível
python3 .claude/medir-consumo.py --dias 14; echo $?  # 3: algum modelo sem preço (relatório inteiro); 0: tudo medido
python3 .claude/medir-consumo.py --sessao <prefixo>  # mede só essa sessão e os subagentes dela
python3 .claude/statusline.test.py             # zero falhas: faixas do rodape
python3 .claude/hooks/aviso-lote.test.py       # zero falhas: hook que sai com 2 aqui encerra o loop do agente
python3 .claude/hooks/aviso-delegacao.test.py  # zero falhas: aviso do navegador
python3 .claude/hooks/aviso-contexto.test.py   # zero falhas: aviso de contexto e linha do cache
python3 .claude/hooks/aviso-leitura.test.py    # zero falhas: aviso de leitura
python3 .claude/hooks/aviso-plano.test.py      # zero falhas: aviso do grafo da feature
python3 .claude/hooks/aviso-consumo.test.py    # zero falhas: aviso de consumo
python3 .claude/hooks/aviso-kit.test.py        # zero falhas: aviso de kit novo
python3 .claude/hooks/aviso-travas.test.py     # zero falhas: aviso de trava desligada
python3 .claude/hooks/trava-pleno.test.py      # zero falhas: pleno sem Decidir vai ao mecanico, subagente que sobe barra
python3 .claude/hooks/trava-escrita.test.py    # zero falhas: subagente não escreve arquivo do projeto pelo Bash
grep -L -e '^maxTurns:' -e '^steps:' .claude/agents/*.md .opencode/agents/*.md
                                               # só os review.md: executor sem teto não para sozinho
grep -L '^effort:' .claude/agents/*.md        # só o review.md: executor sem esforço fixo herda o xhigh do plano
grep -H '^model:' spec/_fontes/review-frontmatter-*.txt .claude/agents/review.md .opencode/agents/review.md
                                               # cada runtime com o modelo do degrau de revisão, nenhum inherit
ls .claude/agents/ .opencode/agents/           # todo tier prometido em roteamento.md existe aqui
ls -l AGENTS.md                                # symlink para CLAUDE.md
git status --porcelain                         # nada de IA aparecendo
```

O teste do plugin do OpenCode pede `git` instalado e a raiz do projeto gravável: ele cria uma pasta descartável dentro da raiz e a apaga ao sair.

E, por último, rodar a skill `spec-analyze` inteira, que é o passo mais caro. Ela é o teste de que a `spec/` continua verdadeira depois do mexido, e a checagem 7B vai cobrar o backup do passo 1. Ela lê a `spec/` do disco e não precisa de nada desta sessão, e cada turno dela relê o contexto inteiro: fechar o Passo 7 primeiro e rodá-la depois de um `/clear`.

## Passo 7 — Fechar

Relatar: o que foi substituído, o que foi portado à mão, o que ficou pendente do usuário (só o que pede decisão dele) e onde está o tar do passo 1.

**A lista do que chegou, para o parecer de consumo.** A skill `consumo` fecha o ciclo anterior pelas correções de consumo que o kit fez desde o parecer anterior, e o `pleno` que a roda em segundo plano pode não ter permissão para ler fora da raiz. A atualização deixa a lista no projeto, regravada a cada vez; ela vai no commit só onde a camada de IA é versionada, como a linha de base. Com o kit vindo do npx, não há o histórico de commits do kit: esta lista pede o clone:

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.14.0 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }
DESDE=$(python3 -c "import json; print(json.load(open('.claude/consumo-baseline.json'))['data'])" 2>/dev/null || date -d '-14 days' +%F 2>/dev/null || date -v-14d +%F)
{ echo "# kit $(git -C "$K" rev-parse --short HEAD) em $(date +%F): commits de peca de consumo desde $DESDE"
  git -C "$K" log --since="$DESDE" --format='%h %ad %s' --date=short -- \
    pecas/claude/medir-consumo.py pecas/claude/statusline.py 'pecas/claude/hooks/aviso-*.py' pecas/claude/settings.json \
    pecas/claude/agents spec/consumo pecas/spec/templates/operacao-barata.md pecas/spec/templates/roteamento.md
} > .claude/consumo-correcoes.txt
```

**Não apagar o tar do passo 1:** é o backup que a checagem 7B conta.

---

## O erro que este arquivo existe para evitar

Rodar `cp` do kit por cima de uma instância. Acontece por parecer eficiente: são dez arquivos, o `cp` é uma linha, e o resultado parece igual. O que se perde são as checagens do `spec-analyze` calibradas para os caminhos daquele projeto, a lista de guarda dele, e a `spec/` inteira descrevendo aquele produto. Nada disso está no git.

O sintoma não aparece na hora: aparece semanas depois, quando a auditoria passa a reportar `N/A` em tudo e ninguém entende por quê.
