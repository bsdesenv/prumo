# Os juízes do prumo: a regra que só existia na sessão do dono vira peça, levada a quem instala

> **Reescrito em 06/12/2026 pela regra do dono: o contraditório é proporcional ao risco e feito perto da execução, não o
> painel completo sempre. O validador calcula o painel pelo risco do plano, o juiz tem um orçamento de turnos que
> enxerga, e a lente de regressão sai, porque a suíte é o portão. Premissa do dono: máxima economia de tokens, mantendo a
> qualidade.**
>
> 05/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 07/12/2026 · devs: 1 ·
> depois: 051226-2-frentes-sem-brecha (fechado em 07/12/2026, HEAD 7014a80: as 30 tarefas concluídas, e o campo `depois:`
> e a conferência conjunta dos planos abertos já estão no validador. Este plano escreve arquivos que o 051226-2 escreveu
> e deixou na `desenv`: `pecas/spec/SKILL.md`, `pecas/spec/templates/roteamento.md`, `instalador/modelos.py`,
> `maquina.json`, `pecas/scripts/verificar-plano.sh`, `pecas/scripts/verificar.test.sh`, `tests/agentes.test.py`,
> `tests/manifesto.test.py`, `tests/modelos.test.py`, `tests/ligar-no-kit.test.py`, `manutencao/gerar-agentes.py`,
> `docs/DOCUMENTACAO.md`, `ATUALIZAR.md`, `CHANGELOG.md` e `CLAUDE.md`. O `manutencao/ligar-no-kit.py` ele já deixou
> montando os agentes pelo mapa de modelos, e este plano não o edita. As linhas citadas no plano são as de 07/12/2026) ·
> o [051226-4](051226-4-o-contrato-depois-da-aprovacao.md) (T-1100 a T-1103) e o
> [051226-6](051226-6-o-guia-de-quem-executa.md) (T-1400, T-1401 e T-1405 a T-1407) escrevem parte dos mesmos arquivos
> (`SKILL.md`, `roteamento.md`, `revisao-fechamento.md`, `verificar-plano.sh`, `verificar.test.sh`, `DOCUMENTACAO.md`,
> `CHANGELOG.md`): a ordem entre os três é do dono. Recomendação: este plano roda primeiro, porque a conferência dos
> outros dois já usa o painel que ele instala, e os dois declaram o `depois:` deles (hoje o validador conjunto os reprova por não declararem) ·
> Pedido do dono em 05/12/2026: os juízes são regra do prumo, levada a quem o instala; em 06/12/2026, proporcionais ao risco.

## Contexto

**O problema.** No que o prumo instala, o juiz é uma frase, e nenhuma peça o faz existir:

- A frase "Sem segunda opinião: o contraditório é dos juízes do nível da tarefa" de `pecas/spec/SKILL.md` (seção "O
  passo de revisão") e `pecas/spec/templates/revisao-fechamento.md:4-5` não dizem quem são os juízes, quando rodam, o que recebem nem o que
  devolvem.
- Não há juiz em `manutencao/agentes/`, `pecas/claude/agents/` nem `pecas/opencode/agents/`, e o `roteamento.md` não o cita.
- A regra mora fora do que o projeto recebe: no `CLAUDE.md` do kit, na D9 do [041226-4](041226-4-otimizacao-pela-f0.md),
  nas seções `## Conferência` dos planos e na memória da sessão do dono.
- O parecer [041226-juizes-e-arquitetura.md](041226-juizes-e-arquitetura.md) (aprovado em 04/12/2026) propôs a peça
  `juiz` com `model: inherit`, que nunca entrou. Este plano a faz entrar e muda essa decisão: com `inherit`, o juiz roda
  no modelo do autor (D3). O `"juiz": ()` no `DESCE` do `trava-pleno` fica (D14).

**O custo, medido em 06/12/2026 nas transcrições do kit** (42 juízes já rodados, subagentes cujo prompt os faz juiz):

| Medida | Valor |
|---|---|
| chamadas por juiz | mediana 15 · p75 39 · p90 86 · máximo 133 |
| até 20 chamadas / de 21 a 30 / acima de 30 | 27 / 2 / 13 |
| contexto lido pelos 13 acima de 30 | 161M dos 189M (85%) |
| lente de regressão (roda a suíte) entre os 13 longos | 9 |
| ferramentas por resposta | 1,13 |

- O teto do Claude Code corta no meio: a transcrição do `mecanico` que bateu `maxTurns: 30` termina numa chamada de
  ferramenta ("Passo ao AC-505"), sem retorno; um `pleno` com 66 também. O modelo não sabe que chegou ao teto, e o
  trabalho se perde.
- Em 06/12/2026, 13 juízes Opus em paralelo esgotaram o limite de 5 h do dono em 20 minutos.

**O rendimento.** As oito rodadas registradas nos planos voltaram com achado aceito, ao menos seis com `BLOQUEIA`: o
contraditório paga onde não há outro verificador. O segundo juiz rende menos: na calibração do
[041226-3](041226-3-f0-os-defeitos-que-travam.md), o melhor juiz pegou 10 dos 13 achados aceitos e o outro somou 3, pelo
dobro do custo. Parte do rendimento é mecânica e cabe no validador, sem token: `escreve` em arquivo gerado (`BLOQUEIA`
do 041226-4) e `grep` de verificação que casa com o próprio texto (fechamento do 051226-2, no AC-933, e o AC-1508 da
versão anterior deste plano). O validador confere a forma do `escreve` (em `verificar-plano.sh`: `-`, glob, caminho absoluto, `..`, espaço e lacuna), não esses dois.

**A estimativa era o ponto fraco.** Na versão anterior, a sessão que escreveu o plano escolhia o nível entre quatro
categorias sem definição, com mínimos sem teto ("um ou mais", "três ou mais"), e na aprovação "o painel não se
economiza". O autor classificava a si mesmo, nada registrava o porquê, e o teste congelava a frase, não a decisão. "Direção
do produto, três ou mais" brigava com a regra da prova: argumento de direção raramente tem `arquivo:linha`.

## Fora de escopo

- **Executar o painel nos planos que já existem.** A conferência do 051226-2, do 051226-4, do 051226-5 e do 051226-6 é da
  sessão do dono, que passa a usar a peça deste plano.
- **Barrar `Bash` do juiz que escreve.** O contrato é a peça: sem `Edit` nem `Write` nas ferramentas, a regra no corpo e
  a triagem da sessão (D16).
- **Hook que dispara juiz.** O validador calcula e imprime o painel; quem chama é a sessão (D14).
- **Medidor.** `medir-consumo.py` já separa o custo por tipo de agente; o `juiz-forte` e o `juiz-medio` aparecem sem
  mudança.
- **Conferir se a linha citada diz o que o plano diz.** Conteúdo, só um leitor confere; o validador confere arquivo
  gerado e grep no próprio plano (D17), e o plano na fila não confere linha (D5).
- **Juiz de regressão.** A suíte é o portão (`sh testar.sh`; nos projetos, `verificar-entrega.sh`); teste que falta vira
  tarefa do `pleno`.
- **Reescrever a peça `etapa` (item 17), as linhas `MONTAGEM:` dos agentes e o catálogo `erros-de-montagem.md`.** Dizem
  "quem corrige a origem é a sessão", e a D18 não os contradiz (a sessão leva ao dono). Alinhar a palavra é de quem
  escreve `manutencao/agentes/etapa.md` (051226-4 e 051226-6), e um plano que os somasse cruzaria os dois.
- **O parecer de 04/12/2026** não é reescrito: este plano o cita e diz o que muda.

## Decisões

D1 a D9 foram fechadas pelo dono em 05/12/2026 e reescritas em 06/12/2026 pela regra proporcional; de D10 em diante, são
escolhas do plano que o dono confere.

- **D1. Isenção.** O juiz recebe o plano (ou o diff) e uma lente, nunca a conclusão do autor nem a de outro juiz. É cético
  e sem bajulação. Não tem cota: não precisa achar nada, mas "nada achado" lista o que conferiu (linha `CONFERIDO:`). Só
  lê: pode provar em cópia numa pasta temporária, e nunca edita nem commita.
- **D2. Prova.** Achado sem prova (`arquivo:linha`, ou comando e saída) não conta e é dispensado com o motivo (linha
  `DISPENSADO:`). O retorno tem formato fixo: até 6 achados (D11), cada um em até 3 linhas
  `BLOQUEIA|CORRIGE|NOTA · prova · problema · correção`, e a última linha é `VEREDITO: fecha|não fecha`. `fecha` só sem
  `BLOQUEIA` e sem `CORRIGE`. No orçamento (D11), devolve o que tem, com `LIMITE: <o que ficou sem conferir>` e
  `VEREDITO: não fecha`.
- **D3. Modelo diferente do autor.** Quem escreveu no degrau médio ou abaixo é julgado no forte, e quem escreveu no forte é
  julgado no médio. Como vale em cada runtime está em D10.
- **D4. Uma lente por risco.** `direção` (o plano resolve o problema certo, no escopo e na ordem certos, sem conferir
  linha), `coerência e execução` e `trava e segurança`. A sessão pode somar `a medida e os números` (plano cujo objetivo
  é um número) ou `o leitor novo` (texto para quem chega), com o motivo no registro. Os juízes de um painel rodam em
  paralelo, na mesma resposta.
- **D5. A escada é calculada pelo validador, não estimada pelo autor.** O `verificar-plano.sh` lê o grafo e imprime
  `painel:`, um juiz por lente, não por tarefa:
  - `coerência e execução` quando alguma tarefa tem `decidir:` ou `possui:` diferente de `-`: há escolha ou contrato sem
    outro verificador;
  - mais `trava e segurança` quando algum `escreve:` cai em caminho de trava: uma pasta `hooks/`, `opencode/plugins/` ou
    `.githooks/`, um `settings.json` ou `settings.local.json`, o `opencode.json` ou um `verificar-*.sh`, e o que casar com
    um padrão de `spec/trava.txt`, que o projeto escreve (um por linha: migração, autenticação, pagamento); sem o arquivo,
    só a lista do kit;
  - `painel: nenhum juiz (mecânica e texto)` sem nenhum dos dois: o verificador é o `verifica:` de cada tarefa, o portão
    e a mutação.

  Quando roda: **plano na fila**, atrás de outro: só o validador; o juiz de `direção` roda quando o plano chega à
  frente da fila, antes da aprovação, sem conferir linha de código, porque até lá o plano da frente muda o código
  citado; plano que não esperou na fila não tem juiz de direção, porque o dono o aprova na hora. **Plano que vai rodar**: `coerência e execução` sobre o plano, antes da
  primeira etapa, e `trava e segurança` sobre o diff das tarefas de trava, depois da última etapa que tem tarefa de trava e antes da
  seguinte, um juiz sobre o diff de todas elas: o risco da trava está no código escrito, e a suíte só cobre o que o plano
  previu. O juiz de trava muda de hora, não soma. Plano aprovado antes desta regra, com conferência de juízes, não repete
  a coerência: só a trava no diff. **Emenda
  que soma critérios a plano aprovado**: o painel das tarefas que ela soma ou muda (o validador diz as tarefas de cada
  lente). A sessão pode subir, com o motivo no registro, e o dono pode pedir `direção` em qualquer plano; descer, não. Acima de 3 juízes numa rodada, só com o ok do dono,
  dito o custo (mediana medida: 15 chamadas e 1,1M de contexto lido por juiz).
- **D6. O cruzado, só no achado contestado.** A sessão aceita o achado ou o rebate com prova. Quando o rebate depende de
  juízo, e não de prova, um juiz novo recebe só esse achado, sem saber quem o trouxe nem a posição da sessão, e o marca
  `CONFIRMADO` ou `REFUTADO`, com a prova da refutação. Reproduzir a prova (rodar o comando, ler a linha) é checagem
  mecânica e vai ao `levantamento`.
- **D7. A triagem é da sessão; o fechamento é um, e só com `BLOQUEIA`.** O confirmado no **código** da tarefa se corrige,
  dentro do escopo dela (`BLOQUEIA` e `CORRIGE` antes de seguir; `NOTA` vira uma linha em `spec/estado.md`); o
  confirmado no **plano** não se corrige aqui, vai ao dono (D18); o errado se rebate com prova; a decisão do dono vira
  pergunta ao dono. Juiz que volta com `LIMITE:` tem duas saídas, sem terceira: 1 rodada só do que ficou sem conferir,
  com orçamento de 6, ou o ponto ao dono; o `LIMITE` entra no registro. Se o painel trouxe `BLOQUEIA`, depois das correções roda 1 juiz de fechamento, só sobre a correção e
  os `BLOQUEIA`, com orçamento de 6; se não fecha, vai ao dono, sem segunda rodada. A severidade é a da tabela "Triagem do
  que voltar", em "O passo de revisão" da `SKILL.md`.
- **D8. O registro.** Cada rodada grava no plano `## Conferência` (ou `## Conferência da emenda N`): a linha `Painel:`
  com a saída do validador e, se subiu, `Acima do painel: <lente>, <motivo>`; uma linha por juiz,
  `<lente> · <modelo> · <n> BLOQUEIA, <n> CORRIGE, <n> NOTA`; as linhas `Aceitos:`, `Rebatidos:` e `Ao dono:`; e, se
  houve, `Fechamento: <modelo> · fecha|não fecha`. Com o medidor do fim da fase, o registro dá achado aceito por juiz e
  por lente: a lente que não rende sai da escada por emenda, com o número.
- **D9. As peças, e o que se lê quando.** O agente `juiz`, só de leitura (corpo em `manutencao/agentes/`, cabeçalhos nos
  dois runtimes, quatro peças geradas); **um** modelo, `pecas/spec/templates/juiz.md` (vai a `spec/_fontes/juiz.md`),
  com o procedimento e os dois prompts; na skill, um parágrafo que o aponta; no roteamento, uma frase; no validador, o
  painel e as duas checagens da D17; o manifesto, os testes e a documentação. A `SKILL.md` (24 KB) se carrega a cada uso
  da skill, e o procedimento do painel só serve quando ele roda: fica no arquivo lido nessa hora. O prompt não repete o
  que o corpo do juiz, que é o prompt de sistema dele, já diz. A descrição de cada agente entra no contexto de toda sessão
  do projeto: a dos juízes fica curta.
- **D10. Dois agentes por runtime, e o `model` por disparo fica de fora.** `juiz-forte` e `juiz-medio`, o mesmo corpo; o
  cabeçalho muda só o nome, a descrição e o modelo. O modelo é o do frontmatter, que o instalador grava pelo papel, nos
  dois runtimes (`AGENTES_POR_PAPEL`, em `instalador/modelos.py`):

  | Agente | Claude Code | OpenCode |
  |---|---|---|
  | `juiz-forte` | papel `principal` (`<MODELO_PRINCIPAL>`, o forte) | papel `pleno` (`<MODELO_PLENO>`, o forte) |
  | `juiz-medio` | papel `pleno` (`<MODELO_PLENO>`, o médio) | papel `principal` (`<MODELO_PRINCIPAL>`, o médio) |

  A escolha é por agente: autor no degrau médio ou abaixo, `juiz-forte`; autor no forte, `juiz-medio`. No Claude Code o
  `Agent` aceita `model` por disparo, mas o parágrafo "O esforço do executor é fixo" do `roteamento.md` manda não usar (um alias fixo ignora o modelo que o
  projeto configurou, inclusive o de gateway); no OpenCode o `task` não tem `model`. Um mecanismo só nos dois, conferível
  por `grep model:`.
- **D11. Números.** Até 6 achados por juiz. **Orçamento**, no corpo: 12 respostas, com as leituras e buscas
  independentes na mesma resposta; o prompt do fechamento e do cruzado dá 6. **Teto duro** de 20 (`maxTurns: 20` no
  Claude Code, `steps: 20` no OpenCode), só contra a fuga: quem governa é o orçamento, porque o teto corta sem retorno
  (Contexto). A medida: mediana de 15 chamadas a 1,13 ferramenta por resposta, que em lote cabe em 12; de 21 a 30 caíram
  só 2 dos 42 juízes. Painel de até 3 juízes sem o ok do dono; fechamento, 1 rodada. `effort: high` no Claude Code, o
  mesmo do `pleno`.
- **D12. Um corpo, dois agentes, no gerador.** `manutencao/gerar-agentes.py` deriva o nome da saída do nome do `.md`
  (`gerar`, `:59`; `saidas`, `:74`). O gerador ganha a tabela `CORPO_COMPARTILHADO = {"juiz-forte": "juiz",
  "juiz-medio": "juiz"}`: o corpo é `juiz.md`, que sozinho não gera saída (não tem cabeçalho). Os outros agentes não mudam.
- **D13. Sem degrau para diferir, o juiz não é isento de modelo.** Se o `principal` e o `pleno` resolvem para o mesmo
  modelo, os dois juízes ficam iguais. O instalador avisa (frase em T-1504), e a sessão registra
  `modelo: igual ao do autor` e leva o ponto ao dono: a lente continua diferente, o modelo não.
- **D14. Quem chama.** O validador calcula o painel; a sessão principal (e o condutor, no Claude Code) chama os juízes.
  O juiz não chama ninguém: o `trava-pleno` ganha `"juiz-forte": ()` e `"juiz-medio": ()` no `DESCE`
  (`trava-pleno.py:29`), no molde do caso `trava-pleno.test.py:92`. O `pleno` não chama o juiz: a regra de subir só pela
  sessão já barra hoje (`alvo not in DESCE[chamador]`, `trava-pleno.py:55`; provado em clone: `pleno` chamando `juiz-forte` sai 2 sem chave nova), então as chaves novas só mudam o juiz como chamador. No OpenCode a `etapa` não tem `juiz` no `permission.task`.
- **D15. A ordem com os outros planos.** O 051226-2, dono da skill, do roteamento, do mapa de modelos, do
  `maquina.json` e do validador, concluiu em 07/12/2026 (HEAD 7014a80), e o `depois:` fica como o registro da ordem: nada
  mais o segura. O 051226-4 e o 051226-6 escrevem parte dos mesmos arquivos, o validador
  inclusive; a ordem entre os três é do dono (cabeçalho). Este plano não toca `prompts.sh`, `frentes/` nem
  `etapa`/`condutor`.
- **D16. O limite honesto da leitura.** `Bash` escreve. O `tools:` do Claude Code e o `permission` do OpenCode tiram
  `Edit` e `Write` (o teste prova); "nunca edita nem commita" no `Bash` é contrato do corpo e triagem da sessão.
- **D17. O validador tira do juiz o achado mecânico.** Duas checagens, cada uma de um achado real:
  - `escreve:` em arquivo com a marca `Gerado por ... a partir de <fonte>` é erro, salvo se a mesma tarefa escreve na
    `<fonte>` (ela regera a cópia). A **marca** é a linha que *começa* por `<!-- Gerado por`, em qualquer ponto antes do
    primeiro `## ` do arquivo (ou no arquivo todo, se ele não tem `## `): a cópia do OpenCode traz a marca na linha 15
    ou 16 (`pleno.md:15`, `etapa.md:16`, `navegador.md:16`), e um cabeçalho mais longo a empurra para além de qualquer
    janela fixa (provado em clone: com 25 linhas, um cabeçalho de 24 linhas a perde). A linha que só cita a marca, como
    a `NOTA` de `manutencao/gerar-agentes.py` (:29, arquivo sem `## `, que a T-1500 escreve), ou um parágrafo depois do
    primeiro `## `, não conta: sem a âncora no começo da linha, o `gerar-agentes.py` seria reprovado. A `<fonte>` da
    marca é um **diretório** (`manutencao/agentes/`): escrever sob o diretório (`manutencao/agentes/frontmatter/claude/juiz-forte.yml`,
    `manutencao/agentes/juiz.md`) conta como escrever na fonte, e o prefixo vale com a barra
    (`manutencao/agentes-x/` não é a fonte). Comparar com o caminho exato reprovaria a T-1502 depois de pronta
    (provado em clone: 4 erros nas quatro cópias dos juízes) e, com ela, a `verifica` da T-1507 e da T-1508, que rodam o
    validador sobre este plano. Vem do `BLOQUEIA` do 041226-4. Num projeto, o agente instalado traz a marca e a fonte
    não existe: a mudança vai ao kit.
  - Item de verificação (`verifica:` ou `Verificação:`) com `grep` sem `!`, que lê o próprio plano com padrão sem `^` e
    sem `[`, é erro: o padrão está na própria linha da verificação, que sempre passa. Vem do AC-933 do 051226-2 e do
    AC-1508 da versão anterior deste plano. `grep` sobre a saída de um comando que recebe o plano não lê o plano: passa.
    Lê o próprio plano o `grep` cujo arquivo é o caminho do plano, ou a variável que o mesmo item atribui a esse caminho
    (`P=docs/plans/<plano>.md; grep -q '...' $P`, o idioma dos planos 051226-4 e 051226-6). Em clone, com a variável
    resolvida, o 051226-4 tem 1 item assim (`grep -q 'feature.md:21' $P`, cujo padrão está na própria linha) e o
    051226-6 tem 0.
- **D18. O executor só sinaliza; o dono corrige o plano.** Decisão do dono, de 07/12/2026: o plano nasce de quem tem
  poder para delegar, e o achado nele é sinalizado a ele, não resolvido por quem executa. (1) Achado no **plano**, de
  juiz, `etapa` ou sessão, se sinaliza com a linha `MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa envolvidos>` e
  a correção proposta, em texto, ao dono; quem executa não edita Contratos, AC, `escreve`, `depende` nem decisões do
  plano. (2) Se bloquear, a tarefa afetada para e o humano é avisado; num projeto instalado, o bloqueante vai também à
  spec (`## Comunicados` do arquivo vivo e `spec/estado.md`). (3) "Corrija antes de seguir" (D7) vale para o achado no
  **código** da tarefa, dentro do escopo dela; achado no plano vai ao dono. (4) Registrar `## Conferência` e
  `## Execução` segue sendo escrita de registro, permitida. A regra mora na seção "Erro de montagem" da skill e do
  roteamento (T-1506); a triagem do `juiz.md` a diz em uma frase (T-1503). A `etapa` (item 17), as linhas `MONTAGEM:` dos
  agentes e o catálogo dizem "a sessão corrige a origem": a sessão leva ao dono, então não há conflito (Fora de escopo).

## Texto decidido

Os testes congelam uma frase por regra, por regex tolerante à redação, e trazem um mutante por regra (a frase trocada
reprova a regra). O executor escreve o texto abaixo sem mudar o sentido.

**O corpo do juiz** (T-1501), `manutencao/agentes/juiz.md`: a nota do OpenCode dos outros corpos,
`# <NOME DO PROJETO> — Juiz` e as seções `## Fonte de verdade`, `## Regras` e `## Retorno`. As regras, uma frase fixa cada:

1. **Isenção:** "Você recebe o plano (ou o diff) e uma lente. Nunca a conclusão do autor nem a de outro juiz: se o prompt
   trouxer uma, ignore-a e diga no retorno."
2. **Ceticismo:** "Seja cético e sem bajulação: não elogie, não concorde por educação, não tem cota. Não precisa achar
   nada; 'nada achado' lista o que conferiu, na linha `CONFERIDO:`."
3. **Só leitura:** "Só leia. Prove em cópia numa pasta temporária; nunca edite nem commite."
4. **Prova:** "Achado sem prova (`arquivo:linha`, ou comando e saída) não conta: vai em `DISPENSADO:` com o motivo."
5. **Escopo:** "Leia o que o prompt cita e o que precisar para provar um achado; não varra o repositório."
6. **Orçamento:** "Seu orçamento é de 12 respostas, ou o que o prompt der. Leituras e buscas independentes vão na mesma
   resposta. No orçamento, devolva o que tem, com `LIMITE:` e `VEREDITO: não fecha`."
7. **Nada fora da lente:** "O que fugir da lente vai a `NOTA`, no máximo uma linha."

`## Retorno`, no formato do painel (até 19 linhas):

```
CONFERIDO: o que leu e provou, numa linha
<BLOQUEIA|CORRIGE|NOTA> · <arquivo:linha, ou comando e saída> · <problema> · <correção mínima>   (até 3 linhas por achado, até 6 achados)
DISPENSADO: <achado sem prova>, <motivo>   (se houver)
LIMITE: <o que ficou sem conferir>   (só no orçamento)
VEREDITO: fecha | não fecha
```

e, no formato do cruzado, quando o prompt o pede:

```
<CONFIRMADO|REFUTADO> · <id do achado> · <a prova que reproduziu, ou a prova da refutação>
```

**Os cabeçalhos** (T-1502). Claude Code, `manutencao/agentes/frontmatter/claude/juiz-forte.yml`: `name: juiz-forte`, a
`description` curta, porque entra no contexto de toda sessão, "Juiz isento do <NOME DO PROJETO>, degrau forte: julga o que
o médio ou abaixo escreveu, pela lente do prompt. Só lê; devolve achados com prova e veredito.", `model: <MODELO_PRINCIPAL>`, `effort: high`, `maxTurns: 20` e `tools: Read, Grep, Glob, Bash`. O `juiz-medio`
muda o nome, "degrau médio: julga o que o forte escreveu" e `model: <MODELO_PLENO>`. OpenCode: `mode: subagent`,
`steps: 20`, `temperature: 0.1`, `permission:` com `edit`, `write`, `task` e `webfetch` em `deny`, `color`, e o `model` da
tabela da D10. Sem "use proactively" na descrição: o juiz é chamado pela sessão, não por inferência.

**O modelo `juiz.md`** (T-1503), lido pela sessão só quando o painel roda, no molde de `revisao-fechamento.md` (nota de
abertura, partes curtas, só o `<...>` se preenche). Cinco partes:

- **Quando.** "Plano na fila: só o validador; na frente da fila, antes da aprovação, 1 juiz de `direção`, sem conferir linha. Plano que vai rodar: o `painel:` que
  o validador imprime: a coerência sobre o plano, antes da primeira etapa, e a trava sobre o diff das tarefas de trava,
  depois da última etapa que as tem. Emenda que soma critérios: o painel das tarefas que ela soma ou muda.
  Mecânica e texto: nenhum juiz." Acima do painel, com o motivo no registro, e `direção` quando o dono pedir; acima de 3 juízes, o ok do dono, com o custo.
- **Quem.** "Autor no degrau médio ou abaixo, `juiz-forte`; autor no forte, `juiz-medio`; sem `model` por disparo."
  Modelos iguais: `modelo: igual ao do autor` no registro e o ponto ao dono. Painel em paralelo, na mesma resposta.
- **O prompt do painel e do fechamento:** "Julgue `<o plano em docs/plans/... ou o diff git diff ...>` pela lente
  `<lente>`. Fonte: `<os trechos que o plano cita, pelo nome ou arquivo:linha>`. Orçamento: `<12, ou 6 no fechamento>`
  respostas." Nada mais: o resto está no corpo do juiz.
- **O prompt do cruzado:** "Reproduza o achado abaixo pela prova dele e marque `CONFIRMADO` ou `REFUTADO`. Você não sabe
  quem o trouxe nem o que a sessão acha dele; refutar exige a prova da refutação (comando e saída, ou `arquivo:linha`).
  Achado: `<id · prova · problema>`. Orçamento: 6 respostas. Retorno no formato do cruzado."
- **A triagem e o registro.** A D6, a D7 (com as duas saídas do `LIMITE`) e a D8, com a tabela de severidade de "O passo de revisão", e a D18 em uma frase:
  "corrija antes de seguir" vale para o achado no código da tarefa, dentro do escopo dela; achado no plano vai ao dono,
  com a linha `MONTAGEM:` e a correção proposta.

**A skill** (T-1506): um parágrafo `**Os juízes.**` depois da tabela "Triagem do que voltar", em "O passo de revisão", e antes do
`---` que precede o título `## Manter a ...`: "O contraditório é proporcional ao risco. O validador imprime o painel (`painel:`); plano
que esperou na fila tem 1 juiz de direção ao chegar à frente, antes da aprovação, sem conferir linha; mecânica e texto, nenhum juiz. Quando roda, quem julga, o prompt, a
triagem e o registro estão em `spec/_fontes/juiz.md`, lido só quando o painel roda." No ponto em que o plano vai ao dono
para aprovar: "antes de pedir a aprovação, o validador, e 1 juiz de direção se o plano esperou na fila". Em "Conduzir a fase": "depois
da última etapa com tarefa na lente `trava e segurança` do `painel:`, o juiz de trava sobre o diff dessas tarefas, antes
da próxima". A
frase "Sem segunda opinião", de "O passo de revisão",
passa a "Sem segunda opinião aqui: o contraditório é dos juízes, em **Os juízes**", e a do `revisao-fechamento.md:4-5`, a
mesma troca.

**O roteamento** (T-1506), depois do parágrafo "O esforço do executor é fixo": "O `model` por disparo segue proibido
também no juiz: a sessão escolhe o agente, `juiz-forte` ou `juiz-medio`, pelo degrau do autor, e o modelo é o do agente
(`spec/_fontes/juiz.md`)."

**A regra do executor que só sinaliza** (T-1506, D18), na seção "Erro de montagem" da skill (a frase "Quem corrige a
origem é a sessão", do bullet "A etapa", passa a "a sessão leva ao dono, que corrige a origem", e entra um bullet
`**Quem corrige.**`) e, em uma frase, na seção `## Erro de montagem` do roteamento (onde "a sessão corrige a origem"
muda igual): "Achado no **plano**, de juiz, `etapa` ou sessão, se sinaliza, não se corrige: a linha `MONTAGEM:` e a
correção proposta, em texto, vão ao dono, que corrige o plano; quem executa não edita Contratos, AC, `escreve`,
`depende` nem decisões do plano. Se o achado bloqueia, a tarefa afetada para e o humano é avisado; em projeto
instalado, o bloqueante vai também à spec (`## Comunicados` do arquivo vivo e `spec/estado.md`). "Corrija antes de
seguir" vale para o achado no **código** da tarefa, dentro do escopo dela; achado no plano vai ao dono. Registrar
`## Conferência` e `## Execução` é escrita de registro e segue permitida."

**A saída do validador** (T-1508), depois das linhas de etapa:
`  painel: <n> juiz(es) · coerência e execução (<tarefas>) · trava e segurança (<tarefas>)`, só com as lentes presentes,
ou `  painel: nenhum juiz (mecânica e texto)`. Os erros: `<tarefa>: escreve em arquivo gerado: <caminho> (edite <fonte>)`
e `<AC ou tarefa>: verificação lê o próprio plano com padrão sem âncora: sempre casa`.

**O aviso do instalador** (T-1504): `aviso: %s: o mesmo modelo no principal e no pleno (%s): o juiz-forte e o juiz-medio
ficam iguais, e o juiz roda no modelo do autor; corrigir com --modelo %s:principal=ID ou --modelo %s:pleno=ID`.

**O CHANGELOG** (T-1507), em `## Não lançado`: "**Os juízes do prumo.** Dois agentes de leitura, `juiz-forte` e
`juiz-medio`, com orçamento de turnos; o painel que o validador calcula pelo risco do plano (nenhum juiz na mecânica e no
texto, e o projeto aponta os caminhos de risco dele em `spec/trava.txt`); a trava julgada no diff, depois da etapa; o
cruzado só no achado contestado; o fechamento só com bloqueio; e o registro `## Conferência`. O validador também
barra `escreve` em arquivo gerado e verificação que lê o próprio plano. Projeto já instalado: o `atualizar` copia os
agentes e o modelo `juiz.md`, e o modelo de cada juiz se grava com `prumo instalar --etapa modelos`."

## Critérios de aceite

#### AC-1500 — O juiz é isento, cético, só lê, prova o que acha e cumpre o orçamento
- Então o corpo diz que o juiz recebe o plano (ou o diff) e uma lente, e nunca a conclusão do autor nem a de outro juiz
- E diz que é cético, sem bajulação e sem cota, e que "nada achado" lista o que conferiu
- E diz que só lê, prova em cópia numa pasta temporária e nunca edita nem commita
- E diz que achado sem prova é dispensado com o motivo
- E diz o orçamento de 12 respostas, a leitura em lote e o `LIMITE:` com `não fecha` ao chegar nele
- E o retorno é de até 6 achados de 3 linhas e termina em `VEREDITO: fecha|não fecha`

Verificação:
1. `python3 tests/juiz.test.py | grep -q '^ok     isenção: recebe o plano ou o diff e uma lente'`
2. `python3 tests/juiz.test.py | grep -q '^ok     ceticismo: sem bajulação, sem cota'`
3. `python3 tests/juiz.test.py | grep -q '^ok     só leitura: prova em cópia temporária'`
4. `python3 tests/juiz.test.py | grep -q '^ok     prova: achado sem prova é dispensado com o motivo'`
5. `python3 tests/juiz.test.py | grep -q '^ok     orçamento: 12 respostas, em lote, e o LIMITE'`
6. `python3 tests/juiz.test.py | grep -q '^ok     formato: até 6 achados de 3 linhas e o VEREDITO'` e `python3 tests/juiz.test.py | grep -c '^ok     mutação: '` dá 8 ou mais

#### AC-1501 — Dois agentes por runtime, só de leitura, com o modelo do frontmatter
- Então o gerador faz `juiz-forte` e `juiz-medio` de um corpo só, e as quatro peças batem com a fonte
- E nenhum cabeçalho dá `Edit` nem `Write` ao juiz, e o teto duro é 20 nos dois runtimes
- E o modelo de cada um é o do papel da D10: no Claude Code `principal` e `pleno`, no OpenCode `pleno` e `principal`

Verificação:
1. `python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py | grep -q '^ok     gerador: um corpo compartilhado gera dois agentes'`
2. `python3 tests/juiz.test.py | grep -q '^ok     cabeçalhos: sem Edit nem Write, teto de 20 turnos, nos dois runtimes'`
3. `python3 tests/juiz.test.py | grep -q '^ok     cabeçalhos: o modelo de cada juiz é o do papel da D10'`

#### AC-1502 — Um modelo de prompt, lido só quando o painel roda
- Então o `juiz.md` diz quando o painel roda: na fila, só o validador, e na frente da fila 1 juiz de direção sem conferir linha; antes de rodar, a coerência sobre o plano; depois da última etapa com trava, a trava sobre o diff; na emenda, o painel do que ela muda; na mecânica e no texto, nenhum
- E o prompt do painel tem o alvo, a lente, a fonte e o orçamento como `<...>`, sem repetir o que o corpo do juiz diz
- E o prompt do cruzado recebe só o achado, sem autoria nem a posição da sessão, e pede a prova da refutação
- E diz a triagem, as duas saídas do `LIMITE`, o fechamento só com `BLOQUEIA` e de uma rodada, e o registro com a linha `Painel:`
- E a triagem diz que "corrija antes de seguir" vale para o achado no código da tarefa, dentro do escopo, e que o achado no plano vai ao dono com a linha `MONTAGEM:`

Verificação:
1. `python3 tests/juiz-prompts.test.py | grep -q '^ok     quando: fila, coerência antes de rodar, trava no diff, emenda e nenhum na mecânica'`
2. `python3 tests/juiz-prompts.test.py | grep -q '^ok     painel: alvo, lente, fonte e orçamento, sem repetir o corpo'`
3. `python3 tests/juiz-prompts.test.py | grep -q '^ok     cruzado: só o achado, sem autoria nem posição, e a prova da refutação'`
4. `python3 tests/juiz-prompts.test.py | grep -q '^ok     triagem, LIMITE, fechamento com BLOQUEIA e registro com Painel'` e `python3 tests/juiz-prompts.test.py | grep -c '^ok     mutação: '` dá 8 ou mais
5. `python3 tests/juiz-prompts.test.py | grep -q '^ok     triagem: o código da tarefa se corrige, o plano vai ao dono'`

#### AC-1503 — O modelo do juiz difere do autor, nos dois runtimes, e o instalador o grava
- Então o mapa do instalador dá a cada juiz o papel da D10 nos dois runtimes, e `ligar-no-kit.py` os monta no `.claude/` do kit, sem ser editado: ele já lê o mapa
- E o `modelos.aplicar` grava o modelo de cada juiz pelo papel, sem tocar no que o projeto escreveu
- E o instalador avisa quando o `principal` e o `pleno` são o mesmo modelo
- E o `juiz.md` diz: autor no degrau médio ou abaixo, `juiz-forte`; autor no forte, `juiz-medio`; sem `model` por disparo

Verificação:
1. `python3 tests/modelos.test.py | grep -q '^ok     papéis: os juízes seguem a tabela da D10 nos dois runtimes'` e `python3 tests/ligar-no-kit.test.py | grep -q '^ok     monta os juízes'`
2. `python3 tests/modelos.test.py | grep -q '^ok     aplicar: cada juiz recebe o modelo do seu papel'`
3. `python3 tests/modelos.test.py | grep -q '^ok     aviso: o mesmo modelo no principal e no pleno iguala os juízes'`
4. `python3 tests/juiz-prompts.test.py | grep -q '^ok     quem: forte para o autor médio, médio para o forte, sem model por disparo'`

#### AC-1504 — O validador calcula o painel pelo risco do plano
- Então o validador imprime `painel:` com `coerência e execução` quando alguma tarefa tem `decidir:` ou `possui:` diferente de `-`
- E soma `trava e segurança` quando algum `escreve:` cai em caminho de trava (`hooks/`, `opencode/plugins/`, `.githooks/`, `settings.json`, `settings.local.json`, `opencode.json` ou `verificar-*.sh`)
- E imprime `painel: nenhum juiz (mecânica e texto)` sem nenhum dos dois, e conta um juiz por lente, não por tarefa
- E soma à lista do kit os padrões de `spec/trava.txt` do projeto, um por linha

Verificação:
1. `grep -q 'coerência e execução' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `sh pecas/scripts/verificar-plano.sh docs/plans/051226-7-os-juizes-do-prumo.md | grep -q 'painel: 2 juízes · coerência e execução (T-1501, T-1506, T-1508) · trava e segurança (T-1505, T-1508)'`
3. `grep -q 'painel: nenhum juiz (mecânica e texto)' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
4. `grep -q 'spec/trava.txt' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

#### AC-1505 — A skill e o roteamento apontam a peça, sem repetir o procedimento
- Então a skill tem o parágrafo **Os juízes**: o contraditório proporcional, o painel do validador, o juiz de direção na frente da fila, nenhum juiz na mecânica e no texto, e o procedimento em `spec/_fontes/juiz.md`
- E a skill pede o validador, e o juiz de direção se o plano esperou na fila, antes de levar o plano ao dono para aprovar
- E a frase "Sem segunda opinião" da skill e do `revisao-fechamento.md` aponta **Os juízes**
- E o roteamento diz que o `model` por disparo segue proibido no juiz, escolhido pelo agente
- E a seção "Conduzir a fase" manda o juiz de trava sobre o diff, depois da última etapa com tarefa de trava
- E o parágrafo **Os juízes** não traz a triagem, o cruzado nem o registro, que moram no `juiz.md` (as outras seções da skill têm "Triagem do que voltar" e o registro da conferência por outro motivo)

Verificação:
1. `python3 tests/juiz-regra.test.py | grep -q '^ok     skill: o parágrafo Os juízes aponta o painel e o juiz.md'`
2. `python3 tests/juiz-regra.test.py | grep -q '^ok     skill: o validador e o juiz de direção antes da aprovação'`
3. `python3 tests/juiz-regra.test.py | grep -q '^ok     a frase Sem segunda opinião aponta Os juízes'`
4. `python3 tests/juiz-regra.test.py | grep -q '^ok     roteamento: sem model por disparo, o juiz pelo agente'`
5. `python3 tests/juiz-regra.test.py | grep -q '^ok     conduzir: o juiz de trava sobre o diff, depois da etapa'`
6. `python3 tests/juiz-regra.test.py | grep -q '^ok     skill: sem triagem, cruzado nem registro'` e `python3 tests/juiz-regra.test.py | grep -c '^ok     mutação: '` dá 6 ou mais

#### AC-1506 — A peça chega ao projeto: manifesto, instalação e atualização
- Então o `maquina.json` copia os quatro agentes (instância, com as lacunas de cada peça) e o modelo `juiz.md` (`spec/_fontes/`)
- E os testes de manifesto, de cópias e de instalação conferem os cinco destinos novos
- E o roteiro `ATUALIZAR.md` lista os quatro agentes entre as peças que podem faltar

Verificação:
1. `python3 tests/manifesto.test.py && python3 tests/lacunas.test.py && python3 tests/juiz.test.py | grep -q '^ok     manifesto: os quatro agentes e as lacunas de cada um'`
2. `python3 tests/instalar-copias.test.py && sh tests/instalacao.test.sh | grep -q 'instância no lugar: .claude/agents/juiz-forte.md'`
3. `python3 tests/juiz-regra.test.py | grep -q '^ok     ATUALIZAR.md: os quatro juízes na lista de peças que podem faltar'`

#### AC-1507 — O juiz não chama ninguém
- Então o `trava-pleno` barra o `juiz-forte` e o `juiz-medio` ao chamar qualquer agente
- E o `pleno` continua sem poder chamar o juiz (guarda de regressão: já vale hoje, e o caso passa antes da T-1505; o que a T-1505 muda é o juiz como chamador)

Verificação:
1. `python3 pecas/claude/hooks/trava-pleno.test.py | grep -q 'o juiz-forte não chama ninguém'` e `python3 pecas/claude/hooks/trava-pleno.test.py | grep -q 'o juiz-medio não chama ninguém'`
2. `python3 pecas/claude/hooks/trava-pleno.test.py | grep -q 'o pleno não chama o juiz'` (guarda de regressão: passa antes da T-1505, e a prova da mudança é o item 1)

#### AC-1508 — A regra está escrita onde o projeto lê
- Então `DOCUMENTACAO.md`, `COMO-REPLICAR.md`, `ATUALIZAR.md` e o `CHANGELOG.md` dizem os dois agentes, o painel calculado (com o `spec/trava.txt`), o orçamento, o cruzado e o registro
- E o `CLAUDE.md` do kit aponta o painel do validador e a peça no lugar da regra solta

Verificação:
1. `python3 tests/juiz-regra.test.py | grep -q '^ok     a documentação: os dois agentes, o painel, o orçamento, o cruzado e o registro'`
2. `python3 tests/juiz-regra.test.py | grep -q '^ok     CLAUDE.md: aponta o painel do validador e a peça'`

#### AC-1509 — O validador barra o achado mecânico
- Então `escreve:` em arquivo com a marca `Gerado por` é erro, salvo se a mesma tarefa escreve na fonte que a marca aponta, e escrever sob o diretório da marca (`manutencao/agentes/`) conta como escrever na fonte
- E a marca é a linha que começa por `<!-- Gerado por`, antes do primeiro `## `, em qualquer linha do cabeçalho; a linha que só a cita não conta
- E item de verificação com `grep` sem `!` que lê o próprio plano (pelo caminho, ou por `P=<plano>` no mesmo item), com padrão sem `^` e sem `[`, é erro, e o `grep` sobre a saída de um comando passa

Verificação:
1. `grep -q 'escreve em arquivo gerado' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -q 'verificação lê o próprio plano' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
3. `grep -q 'escreve sob o diretório da marca conta como escrever na fonte' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
4. `grep -q 'marca depois da linha 25' pecas/scripts/verificar.test.sh && grep -q 'marca só citada não conta' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
5. `grep -q 'plano nomeado por variável do item' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

#### AC-1510 — O executor só sinaliza; o dono corrige o plano
- Então a seção "Erro de montagem" da skill e a do roteamento dizem que achado no plano (de juiz, `etapa` ou sessão) se sinaliza com a linha `MONTAGEM:` e a correção proposta em texto, e que quem executa não edita Contratos, AC, `escreve`, `depende` nem decisão do plano
- E dizem que o bloqueio para a tarefa afetada e avisa o humano, e que num projeto instalado o bloqueante vai também à spec (`## Comunicados` do arquivo vivo e `spec/estado.md`)
- E dizem que "corrija antes de seguir" vale para o achado no código da tarefa, dentro do escopo dela, e que o achado no plano vai ao dono
- E dizem que registrar `## Conferência` e `## Execução` segue sendo escrita de registro, permitida
- E a sessão leva o achado ao dono, que corrige a origem: a frase "a sessão corrige a origem" sai da skill e do roteamento

Verificação:
1. `python3 tests/juiz-regra.test.py | grep -q '^ok     regra: achado no plano é sinalizado ao dono, e o executor não edita contrato, AC, escreve, depende nem decisão'`
2. `python3 tests/juiz-regra.test.py | grep -q '^ok     regra: o bloqueio para a tarefa, avisa o humano e vai à spec do projeto instalado'`
3. `python3 tests/juiz-regra.test.py | grep -q '^ok     regra: corrija antes de seguir vale para o código da tarefa, e o plano vai ao dono'`
4. `python3 tests/juiz-regra.test.py | grep -q '^ok     regra: Conferência e Execução seguem como escrita de registro'`
5. `python3 tests/juiz-regra.test.py | grep -q '^ok     regra: a sessão leva ao dono, que corrige a origem'` e `python3 tests/juiz-regra.test.py | grep -c '^ok     mutação: regra do executor'` dá 6 ou mais

## Fechamento

Passos do fim do plano, que a sessão conduz (não são tarefas do grafo, porque tocam fora do repositório):

1. `sh testar.sh` verde, `python3 manutencao/ligar-no-kit.py` para montar os juízes no `.claude/` do kit, e `python3
   pecas/claude/medir-consumo.py` (o `juiz-forte` e o `juiz-medio` aparecem quando houver painel).
2. **Depois que a peça entrar na `desenv`, a regra sai da memória da sessão do dono.** A sessão apaga da memória o que a
   peça e a skill passaram a guardar (`review-com-agente-juiz.md` e, se for só a regra do juiz,
   `proposta-conferida-no-codigo.md`; o dono confere qual é qual) e as linhas deles no `MEMORY.md`, e deixa um ponteiro:
   "os juízes são regra do prumo: `spec/_fontes/juiz.md` e o `painel:` do validador". Regra duplicada na memória e na
   peça deriva em silêncio.

## Grafo de execução

As linhas citadas nos `contexto` são de 07/12/2026 (HEAD 7014a80, com o 051226-2 fechado), e as tarefas que rodam antes as
movem: cada `contexto` traz também o nome (função, campo, seção ou frase), e o executor acha o trecho pelo nome.

```plano
limite: 3
devs: 1
depois: 051226-2-frentes-sem-brecha
justificativa: 9 tarefas; a etapa 1 abre o gerador, o corpo do juiz e o validador, em arquivos disjuntos; o modelo de prompt espera o formato do juiz e o painel do validador; a skill espera o modelo; a doc é a última, porque descreve o que as outras escrevem

### T-1500 — O gerador faz dois agentes de um corpo só [concluida]
- refs: AC-1501
- depende: -
- escreve: manutencao/gerar-agentes.py, tests/agentes.test.py
- possui: -
- le: -
- contexto: D12; manutencao/gerar-agentes.py, `gerar` (:59, lê `nome + ".md"`) e `saidas` (:74, lista os `.md`); o molde do caso é tests/agentes.test.py:38-46 (o caso de `gerar.saidas()`; o arquivo hoje não troca `gerar.FONTE`, e a troca por uma fonte temporária com `corpo.md` e dois cabeçalhos de runtime é nova); o count de tests/agentes.test.py:39 ("11 cópias: 6 do Claude e 5 do opencode") não muda aqui, é da T-1502
- prova: `CORPO_COMPARTILHADO` existe e vale só para as chaves dele; com a fonte temporária, o gerador faz as duas saídas do mesmo corpo e não faz saída do corpo sem cabeçalho; os agentes de hoje saem iguais (`--verificar` sai 0); mutante: sem a tabela, o caso do corpo compartilhado falha
- verifica: python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py
- executor: mecanico
- decidir: -

### T-1501 — O corpo do juiz: isenção, prova, orçamento e formato congelados [concluida]
- refs: AC-1500
- depende: -
- escreve: manutencao/agentes/juiz.md, tests/juiz.test.py
- possui: formato-do-juiz
- le: -
- contexto: D1, D2, D6, D11, D16 e o texto decidido do corpo (as sete regras e os dois formatos de retorno); o molde do corpo é manutencao/agentes/levantamento.md (nota do OpenCode, ## Fonte de verdade, ## Regras de execução, ## Retorno); o molde do teste é tests/etapa.test.py:30-43 (`conferir`, `ler`) e a mutação por `replace` de :285-286, e tests/agentes.test.py:101-121 (campos na ordem); o teste lê só `manutencao/agentes/juiz.md` nesta tarefa, as geradas são da T-1502
- prova: os seis casos do AC-1500, cada regra com a sua frase e o seu mutante (a frase trocada reprova a regra): isenção, ceticismo, só leitura, prova, escopo, orçamento, nada fora da lente e o formato (com o VEREDITO, o LIMITE e o cruzado); oito mutantes ao todo
- verifica: python3 tests/juiz.test.py
- executor: pleno
- decidir: pergunta: cada regra se congela por frase fixa | por regex tolerante à redação, de modo que o teste reprove a regra trocada e não a vírgula

### T-1502 — Os cabeçalhos, as quatro peças geradas e o que o teste de agentes espera [concluida]
- refs: AC-1501, AC-1506
- depende: T-1500, T-1501
- escreve: manutencao/agentes/frontmatter/claude/juiz-forte.yml, manutencao/agentes/frontmatter/claude/juiz-medio.yml, manutencao/agentes/frontmatter/opencode/juiz-forte.yml, manutencao/agentes/frontmatter/opencode/juiz-medio.yml, pecas/claude/agents/juiz-forte.md, pecas/claude/agents/juiz-medio.md, pecas/opencode/agents/juiz-forte.md, pecas/opencode/agents/juiz-medio.md, tests/agentes.test.py, tests/juiz.test.py
- possui: -
- le: -
- contexto: D10, D11, D12 e o texto decidido dos cabeçalhos; o corpo `manutencao/agentes/juiz.md` e o `tests/juiz.test.py` são da T-1501; os moldes são manutencao/agentes/frontmatter/claude/levantamento.yml e frontmatter/opencode/navegador.yml (permission com edit, write, task e webfetch em deny); a geração é `python3 manutencao/gerar-agentes.py`, nunca à mão; tests/agentes.test.py:39 ("11 cópias: 6 do Claude e 5 do opencode") passa a "15 cópias: 8 do Claude e 7 do opencode" (confira com `grep -n 'len(mapa)' tests/agentes.test.py`), e os casos do formato `## Retorno` (:101-121) e da regra a (:124-125, "Nada fora do critério" e "vai a `RESTA`") passam a pular `juiz-forte` e `juiz-medio`, que têm o formato do painel e o caso próprio em tests/juiz.test.py
- prova: o gerador faz as quatro peças e `--verificar` sai 0; os juízes não têm Edit nem Write, têm teto 20, e o modelo de cada um é o da tabela da D10 nos dois runtimes; o manifesto do teste de agentes está no número novo; mutante: `Edit` somado ao `tools` do juiz reprova o caso
- verifica: python3 manutencao/gerar-agentes.py && python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py && python3 tests/juiz.test.py
- executor: mecanico
- decidir: -

### T-1503 — O modelo juiz.md: quando, quem, os dois prompts, a triagem e o registro [concluida]
- refs: AC-1502, AC-1503
- depende: T-1501, T-1508
- motivo_depende: o modelo cita o formato de retorno do corpo (T-1501, contrato formato-do-juiz) e a linha `painel:` do validador (T-1508, contrato painel-do-validador)
- escreve: pecas/spec/templates/juiz.md, tests/juiz-prompts.test.py
- possui: -
- le: formato-do-juiz, painel-do-validador
- contexto: D3 a D8, D11, D13, D18 (uma frase na triagem) e o texto decidido do modelo (as cinco partes); o molde é pecas/spec/templates/revisao-fechamento.md inteiro (nota de abertura, parágrafo com `<...>`, bloco de retorno); o molde do teste é tests/skill-spec.test.py:53-60 (lê o template); o prompt do painel não repete o corpo: sem "edite" e sem o bloco de retorno; nesta tarefa o teste lê só o modelo, o manifesto é da T-1504
- prova: os cinco casos do AC-1502 (o quinto é a triagem do código e do plano) e o "quem" do AC-1503; mutantes: sem o juiz de direção na frente da fila, sem a trava sobre o diff, sem a lente entre os `<...>`, com "nunca edite" no prompt do painel, sem "só o achado" no cruzado, sem as duas saídas do `LIMITE`, sem o fechamento só com `BLOQUEIA` e sem o achado no plano ao dono na triagem reprovam cada um o seu caso (oito mutantes)
- verifica: python3 tests/juiz-prompts.test.py
- executor: mecanico
- decidir: -

### T-1504 — O manifesto, o mapa de modelos, o aviso e os testes de instalação [concluida]
- refs: AC-1503, AC-1506
- depende: T-1502, T-1503
- motivo_depende: o teste de manifesto confere que cada origem existe no kit, e a origem `spec/_fontes/juiz.md` é o modelo que a T-1503 cria
- escreve: maquina.json, instalador/modelos.py, tests/manifesto.test.py, tests/modelos.test.py, tests/ligar-no-kit.test.py, tests/instalar-copias.test.py, tests/instalacao.test.sh, tests/juiz.test.py
- possui: -
- le: -
- contexto: D10, D13 e o texto do aviso; maquina.json, as entradas da `etapa` (:454 e :505, molde das quatro novas: sinal `claude` ou `opencode`, `executavel: false`, lacunas `<NOME DO PROJETO>` mais o `<MODELO_...>` do papel de cada agente) e a de `revisao-fechamento.md` (:361, molde da de `spec/_fontes/juiz.md`, `lacunas: []`); instalador/modelos.py, `AGENTES_POR_PAPEL` (:46-56, quatro linhas novas pela tabela da D10) e `avisos` (:129, soma o aviso sem trocar os de hoje); manutencao/ligar-no-kit.py **não se edita**: o `AGENTES` dele (:36-37) já sai de `AGENTES_POR_PAPEL` (sem o navegador), e as duas linhas do Claude no mapa montam `juiz-forte` (principal) e `juiz-medio` (pleno) sozinhas (provado em clone: com o mapa novo e as peças, o `--raiz` temporário traz os dois, `model: opus` e `model: sonnet`); tests/manifesto.test.py, `COPIAS_PASSO_6` (:43-62, cinco linhas novas), tests/instalar-copias.test.py, `HARNESS` (:19-27), tests/instalacao.test.sh (a lista de instâncias de `for i in`, :91-102), tests/ligar-no-kit.test.py (:58-65: o caso `monta os cinco agentes e o settings` passa a sete agentes, e o caso novo `monta os juízes` confere o modelo de cada um), tests/modelos.test.py (:107-141, molde do caso de `aplicar` por papel); os casos novos têm os nomes do AC-1503 e do AC-1506; o caso do manifesto vai em tests/juiz.test.py
- prova: o manifesto copia os quatro agentes e o modelo; o mapa dá a cada juiz o papel da D10; `aplicar` grava o modelo pelo papel e preserva o que o projeto escreveu; o aviso sai com `principal` igual a `pleno`; a lista `monta os cinco agentes e o settings` passa a sete agentes (provado em clone: com o mapa novo, sem essa troca, ela falha); mutante: o `juiz-forte` do Claude no papel `pleno` reprova o caso do mapa
- verifica: python3 tests/manifesto.test.py && python3 tests/lacunas.test.py && python3 tests/modelos.test.py && python3 tests/ligar-no-kit.test.py && python3 tests/instalar-copias.test.py && python3 tests/juiz.test.py && python3 tests/instalar.test.py
- executor: mecanico
- decidir: -

### T-1505 — O trava-pleno não deixa o juiz chamar ninguém [concluida]
- refs: AC-1507
- depende: -
- escreve: pecas/claude/hooks/trava-pleno.py, pecas/claude/hooks/trava-pleno.test.py
- possui: -
- le: -
- contexto: D14; pecas/claude/hooks/trava-pleno.py, o `DESCE` (:29; a docstring :4-18 diz que agente fora dele não é conferido), e o molde do caso, pecas/claude/hooks/trava-pleno.test.py:92 (`barra(agente="navegador", de="pleno", ...)`) e a função `barra` (:40-42)
- prova: o `juiz-forte` e o `juiz-medio` chamando qualquer agente saem 2 com "só se desce"; o `pleno` chamando o juiz já sai 2 hoje (guarda de regressão: o caso passa antes desta tarefa e não prova a mudança); mutante: sem as duas chaves novas no `DESCE`, os casos do juiz como chamador passam a sair 0 e reprovam (o do `pleno` não muda)
- verifica: python3 pecas/claude/hooks/trava-pleno.test.py
- executor: mecanico
- decidir: -

### T-1506 — A skill, o roteamento e a revisão apontam a peça, e o executor só sinaliza o plano [concluida]
- refs: AC-1505, AC-1510
- depende: T-1503, T-1508
- motivo_depende: a skill aponta o modelo `juiz.md` (T-1503) e a linha `painel:` do validador (T-1508, contrato painel-do-validador)
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md, pecas/spec/templates/revisao-fechamento.md, tests/juiz-regra.test.py
- possui: -
- le: painel-do-validador
- contexto: D5, D9, D10, D18 e o texto decidido da skill, do roteamento e da regra do executor que só sinaliza; pecas/spec/SKILL.md, pelos nomes: a seção "Conduzir a fase" (ali entra a frase do juiz de trava), a seção "Erro de montagem" (a D18 entra aqui: o bullet "A etapa" troca "Quem corrige a origem é a sessão" por "a sessão leva ao dono, que corrige a origem", e entra o bullet novo "Quem corrige"), a seção "O passo de revisão" (a frase "Sem segunda opinião" e a tabela "Triagem do que voltar", depois da qual entra o parágrafo, antes do `---` que precede o título `## Manter a ...`); pecas/spec/templates/roteamento.md, o parágrafo "O esforço do executor é fixo" (depois dele entra a frase do juiz) e a seção `## Erro de montagem` (a frase "a sessão corrige a origem" muda igual, e entra a frase da regra); pecas/spec/templates/revisao-fechamento.md:4-5; o molde do teste é tests/skill-spec.test.py:46-90 (`conferir`, `ler`, `secao`, `paragrafo`) e :513-515 (caso e mutação de um parágrafo); o tests/montagem.test.py prende a seção "Erro de montagem" da skill e do roteamento (a linha `MONTAGEM:`, a frase da aprovação): as edições não tiram nenhuma, e ele roda na `verifica`; a regra da D18 não toca `manutencao/agentes/` nem o catálogo, que nenhuma tarefa deste plano escreve (Fora de escopo); o teste mora em arquivo próprio, porque o skill-spec.test.py é de outros planos
- prova: os seis casos do AC-1505, cada um com mutante: sem "proporcional", sem `spec/_fontes/juiz.md`, sem o juiz de direção antes da aprovação, sem "sem `model` por disparo" no roteamento, sem o juiz de trava em "Conduzir a fase", e a palavra "cruzado" posta na skill reprova o caso de não repetir; os cinco casos do AC-1510 (a sinalização com a linha `MONTAGEM:` e a proibição de editar o plano, o bloqueio e a spec, o código contra o plano na triagem, a escrita de registro e "a sessão leva ao dono"), conferindo as frases na skill e no roteamento, e seis mutantes (`regra do executor`): sem "dono corrige", sem "não edita Contratos, AC, `escreve`, `depende` nem decisões", sem o bloqueio e o aviso ao humano, sem a spec do projeto instalado, sem a ressalva do código, sem a escrita de registro, e "a sessão corrige a origem" posta de volta
- verifica: python3 tests/juiz-regra.test.py && python3 tests/skill-spec.test.py && python3 tests/etapa.test.py && python3 tests/montagem.test.py
- executor: pleno
- decidir: código não lido: em que linha da skill o plano vai ao dono para aprovar (a frase `SKILL.md:46`, "Aprovar o plano aprova essa edição", é uma pista, não a regra), para pôr ali a frase do validador e do juiz de direção

### T-1507 — A documentação, o roteiro de atualização, o CLAUDE.md do kit e o CHANGELOG [concluida]
- refs: AC-1506, AC-1508
- depende: T-1504, T-1506
- motivo_depende: a doc descreve o que a T-1504 registra e o que a T-1506 escreve na skill
- escreve: docs/DOCUMENTACAO.md, COMO-REPLICAR.md, ATUALIZAR.md, CHANGELOG.md, CLAUDE.md, tests/juiz-regra.test.py
- possui: -
- le: -
- contexto: o `tests/juiz-regra.test.py` é da T-1506; o texto decidido do CHANGELOG; ache cada trecho pela frase, não pela linha: docs/DOCUMENTACAO.md, a lista dos subagentes (:165 e :345), a tabela dos papéis (`| Papel | Claude Code, degrau |`, :669, linha nova `Juiz`), as peças copiadas (:1312 e :1327) e os subagentes por degrau (:1904), mais o `painel:`, o `spec/trava.txt` e as duas checagens da D17 do validador; COMO-REPLICAR.md:84-87 e :328-333; ATUALIZAR.md, a lista `for alvo in` (:94, uma linha por agente, no molde da `etapa`), a regex dos executores prometidos (:135, ganha `juiz-forte|juiz-medio`), :175 e :247; CHANGELOG.md, `## Não lançado` (:7); o `CLAUDE.md` do kit troca a regra solta ("Juiz só para desenho novo ou trava...") por "Juízes: o painel é o que `verificar-plano.sh` imprime, e o procedimento está em `pecas/spec/templates/juiz.md`; plano que esperou na fila, 1 juiz de direção antes da aprovação. Achado sem prova não conta: é dispensado, com o motivo."; tests/etapa.test.py:361 e :385 leem a linha do ATUALIZAR.md que começa por "| `.claude/agents/mecanico.md`": não mexer nela, acrescentar uma linha nova para os juízes
- prova: a documentação diz os dois agentes, o painel calculado, o orçamento, o cruzado e o registro; o roteiro lista os quatro; o `CLAUDE.md` aponta o painel e a peça; o CHANGELOG tem a entrada em `## Não lançado`; `tests/etapa.test.py` segue verde; mutante: sem `juiz-forte` na lista do roteiro, o caso reprova
- verifica: python3 tests/juiz-regra.test.py && python3 tests/etapa.test.py && python3 tests/manifesto.test.py && sh pecas/scripts/verificar-plano.sh docs/plans/051226-7-os-juizes-do-prumo.md
- executor: mecanico
- decidir: -

### T-1508 — O validador calcula o painel e barra o achado mecânico [concluida]
- refs: AC-1504, AC-1509
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: painel-do-validador
- le: -
- contexto: D5, D17 e o texto decidido da saída; pecas/scripts/verificar-plano.sh: a raiz do projeto (`raiz_do_plano`, :38), os campos (`campo == "escreve"`, `"possui"` e `"decidir"`, :377-385), a checagem do `escreve` (:190-204), o reconhecimento da `Verificação:` do AC (:292-295) e as linhas de etapa (`linha = "  etapa "`, :730), depois das quais entra o `painel:`; a marca de gerado é a linha que COMEÇA por `<!-- Gerado por manutencao/gerar-agentes.py a partir de manutencao/agentes/. Editar a fonte, não esta cópia. -->` (pecas/claude/agents/mecanico.md:10), em qualquer ponto antes do primeiro `## ` do arquivo (D17); a fonte dela é o diretório `manutencao/agentes/`, e escrever sob ele conta; o alvo de cada `grep` da verificação inclui a variável que o item atribui ao caminho do plano (`P=...; grep ... $P`); o projeto pode ter `spec/trava.txt` (um padrão ERE por linha, `#` comenta), lido a partir da raiz; sem ele, só a lista do kit; o teste é pecas/scripts/verificar.test.sh (206 casos hoje, resumo na última linha): os casos novos da D17 entram num bloco depois do `degrau_projeto`, no molde dele e do `pasta-do-plano-nao-e-plano` (`mktemp -d` com `.git`, o plano gerado por `printf` no próprio teste, porque `fixtures/` não está no `escreve`, e `passou` ou `falhou` mais `falhas`)
- prova: casos novos no verificar.test.sh: `decidir:` e `possui:` dão coerência; `escreve:` em `hooks/` e em `verificar-*.sh` dão trava, e um padrão de `spec/trava.txt` numa raiz temporária também; tarefa mecânica dá `painel: nenhum juiz (mecânica e texto)`; três tarefas de trava dão um juiz; `escreve:` em arquivo com a marca dá erro (`gerado sem fonte`), e com a fonte na mesma tarefa passa, inclusive sob o diretório (`escreve sob o diretório da marca conta como escrever na fonte`, com a cópia dos dois runtimes e os `.yml` de `manutencao/agentes/frontmatter/`); `manutencao/agentes-x/` não é a fonte e dá erro; marca depois da linha 25, antes do primeiro `## ` (cabeçalho de 30 linhas), dá erro (`marca depois da linha 25`); marca só citada não conta e passa (`marca só citada não conta`: a linha que cita a marca sem começar por ela, como a `NOTA` do `gerar-agentes.py`, e a marca depois do primeiro `## `); `grep` sem `!` que lê o próprio plano, sem âncora, dá erro, e `! grep`, padrão com `^`, o truque `[o]` e `grep` sobre a saída de um comando que recebe o plano passam; o plano nomeado por variável do item (`P=<plano>; grep -q 'x' $P`) dá erro (`plano nomeado por variável do item`); neste plano, a saída é a do AC-1504; mutantes: sem `hooks/` no padrão de trava, o caso da trava falha; sem a exceção da fonte, o caso da regeração falha; com a comparação exata no lugar do prefixo de diretório, o caso do diretório da marca falha; com a janela fixa de 25 linhas, o caso da marca depois da linha 25 falha; sem a âncora no começo da linha, o caso da marca só citada falha; sem resolver a variável, o caso do plano nomeado por variável falha
- verifica: sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/051226-7-os-juizes-do-prumo.md
- executor: pleno
- decidir: pergunta: o alvo e o padrão de cada grep da verificação saem por regex no próprio awk | por um passo em sh antes dele; nos dois, `! grep`, o padrão com âncora ou colchete e o grep sobre a saída de um comando passam, e o grep sem âncora sobre o próprio plano cai
```

## Conferência

Na fila, em 06/12/2026, pela regra de então: o validador e 1 juiz de `direção`, sem conferir linha.

Painel: `plano ok`, 9 tarefas em 4 etapas; na fila, só `direção`.
`direção` · Sonnet (`general-purpose`, porque os agentes juiz ainda não existem) · 0 BLOQUEIA, 3 CORRIGE, 2 NOTA (3 chamadas, 3 ferramentas, 136k de contexto lido)

- Aceitos: o que a sessão faz com o `LIMITE` (D7: uma rodada só do que ficou sem conferir, ou o dono); a lista de
  caminhos de trava do kit não enxerga o risco do projeto (D5 e T-1508: `spec/trava.txt`); o dono pode pedir `direção`
  em qualquer plano (D5); a descrição dos juízes entra em toda sessão e fica curta (D9).
- Aceito com outra correção: a trava se julgava antes de o código existir. O juiz pediu um juiz a mais sobre o diff; o
  juiz de trava muda de hora e julga o diff depois da etapa (D5), e o painel fica em 2.
- Rebatidos: nenhum. Ao dono: nada.
- Fechamento: não roda, porque não houve `BLOQUEIA` (D7).

Aprovado pelo dono em 06/12/2026, com a regra da fila ajustada (D5). A ordem é a do `depois:`: 051226-2, este, 051226-4
e 051226-6.

Painel de rodar: `coerência e execução` sobre o plano, antes da primeira etapa, no Sonnet (o autor é Opus); `trava e
segurança` sobre o diff da T-1505 e da T-1508, depois da etapa 1, no Opus (os autores do código são o `mecanico` e o
`pleno`); os dois no `general-purpose`, porque os agentes juiz ainda não existem.

Antes da primeira etapa, em 07/12/2026:

Painel: `coerência e execução` sobre o plano, antes da primeira etapa, no Sonnet (orçamento 12), HEAD 7014a80.
- coerência e execução · sonnet · 0 BLOQUEIA, 3 CORRIGE, 2 NOTA (VEREDITO: não fecha, por CORRIGE)

Aceitos pelo dono (07/12/2026), aplicados ao plano:
- CORRIGE 1: a D17, a T-1508 e o AC-1509 dizem que escrever sob o diretório da marca (`manutencao/agentes/`) conta como
  escrever na fonte (prefixo com a barra), com casos e mutante novos no `verificar.test.sh`.
- CORRIGE 2: a marca é a linha que começa por `<!-- Gerado por`, antes do primeiro `## ` (a janela de 15 linhas perdia
  `etapa.md:16` e `navegador.md:16`; a de 25 perde um cabeçalho de 24 linhas; sem a âncora, o `gerar-agentes.py:29` seria
  reprovado); a D17, o AC-1509 e a T-1508 trazem os casos.
- CORRIGE 3: números e linhas refeitos pelos de hoje (SKILL.md, roteamento.md, modelos.py, agentes.test.py com 11 cópias
  hoje e 15 depois, 206 casos no verificar.test.sh, maquina.json, DOCUMENTACAO, etapa.test.py), D7 e T-1506 por nome de
  seção, e o cabeçalho reescrito com o 051226-2 fechado.
- NOTA 1: `manutencao/ligar-no-kit.py` saiu do `escreve` da T-1504 (ele já monta os agentes pelo mapa); "monta os juízes"
  é só caso de teste, e a lista `monta os cinco agentes e o settings` passa a sete. Nenhuma escrita cruzada nova, e a
  ordem das etapas não muda.
- NOTA 2, reescrita: o AC-1507 item 2 e a prova da T-1505 dizem que o caso do `pleno` é guarda de regressão (já passa
  hoje); a mudança é provada pelo juiz como chamador.
- Acréscimo do dono: a regra de que o executor só sinaliza e o dono corrige o plano (D18), com o AC-1510 e quatro
  casos mais seis mutantes na T-1506, e uma frase na triagem do `juiz.md` (AC-1502 item 5, T-1503).
Rebatidos: nenhum. O ponto dispensado pelo juiz (o `grep -q 'feature.md:21' $P` do 051226-4, linha 214) foi provado em
clone: o validador de hoje não lê comando de `Verificação:`, então nada reprova hoje; com a variável `P=<plano>`
resolvida, como a D17 passou a dizer, a checagem acha esse 1 item no 051226-4 e 0 no 051226-6 (sem resolver, 0 nos
dois). Não é rebatido: virou texto da D17.
Ao dono: ancorar o item da linha 214 do 051226-4 (`^`, ou `[f]eature.md:21`) antes de o 051226-4 rodar depois deste
plano; o 051226-4 não foi tocado. A `etapa` (item 17), os agentes e o catálogo `erros-de-montagem.md` seguem dizendo
"a sessão corrige a origem"; alinhar a palavra é de quem escreve `manutencao/agentes/etapa.md` (051226-4 e 051226-6).
Sem BLOQUEIA, não há juiz de fechamento (regra de triagem).

Depois da etapa 1, em 07/12/2026:

Painel: `trava e segurança` depois da etapa 1, 1 juiz no Opus (orçamento 12), sobre o diff da T-1505 (eb3a453) e da
T-1508 (bed23a9).
- trava e segurança · opus · 0 BLOQUEIA, 3 CORRIGE, 3 NOTA (VEREDITO: não fecha, por CORRIGE)

Aceitos: CORRIGE 1, 2 e 3 e a NOTA I do validador, corrigidos no 60fe482; resto do que conferiu: trava-pleno 34/34 e o
hook sai 2 em pleno→juiz, juiz→juiz e juiz-medio→general-purpose; verificar.test.sh 244 ok; `..` e `agentes-x/`
reprovam; tarefa concluída fica fora da checagem por desenho.
Rebatidos: DISPENSADO: juiz sem trava no OpenCode (o `permission.task: deny` é da T-1502, pendente); lançar agente por
Skill ou SendMessage (sem prova de rota assim no kit).
Ao dono: (1) a D17 escrita assim deixa passar `.*` antes de `[` e `cat <plano> | grep` (a D17:197 diz que passa):
decidir a redação da D17 e do AC-1509 (MONTAGEM, D18); (2) o plano inválido some do `--donos` sem aviso e a
trava-frente perde o dono (fail-open): decidir entre escrever o plano descartado no stderr ou mantê-lo como dono
(fail-closed); (3) o texto decidido do corpo do juiz (T-1501, plano:218-247) não traz a linha `MONTAGEM:`, que
tests/montagem.test.py:134-140 exige; o condutor pôs um parágrafo em `## Retorno` do juiz.md: decidir se o parágrafo
entra no texto decidido; (4) o AC-1507 item 2 diz "passa antes da T-1505", o que não era literalmente verdade (o caso
não existia e o harness não imprimia os que passam); (5) o "até 19 linhas" do retorno do juiz soma 20 a 22 no formato
cheio (o pleno propôs "até 22"): decidir o teto; (6) 051226-4 e 051226-6 continuam reprovando por falta de `depois:` e
pela linha 214 do -4.

## Execução

- **Fechamento em 07/12/2026:** 9 tarefas em 4 etapas, todas `[concluida]`; HEAD e664d19; `sh testar.sh` com 81
  harnesses verdes (depois do `git pull --rebase` de origin/desenv, que trocou os hashes dos commits locais: os daqui
  são os de depois).
- **Juízes:** `coerência e execução` (Sonnet) antes da etapa 1: 0 BLOQUEIA, 3 CORRIGE, 2 NOTA; as correções no plano
  foram aprovadas pelo dono (b5360f6). `trava e segurança` (Opus) depois da etapa 1: 0 BLOQUEIA, 3 CORRIGE, 3 NOTA; os
  CORRIGE e a NOTA I corrigidos no validador (60fe482, antes 29a65b5); Conferência em 4ad0dad (antes f384d1e).
- **SUBIDAS:** nenhuma; T-1501 e T-1505 tiveram uma volta extra no mesmo degrau.
- **Correções dentro do escopo das tarefas:** a nota de par do juiz.md (e9d22f7); os harnesses do trava-pleno e da
  instalação passaram a imprimir os casos que passam (os `grep` dos AC dependiam disso). A troca da regra do juiz no
  CLAUDE.md, com o ok do dono (e0d3921).
- **Fora do plano, na mesma sessão:** o assumir.test.sh do 051226-2 portável no awk do macOS (c54d2de, a confirmar no
  CI).
- **Medida da fase (`python3 pecas/claude/medir-consumo.py`; é o histórico inteiro da sessão, inclui as fases
  anteriores):** 2542 chamadas de API, contexto lido 193M, custo equivalente US$ 100.40; por agente: etapa US$ 46.79,
  pleno US$ 33.57, general-purpose US$ 6.45, mecanico US$ 1.71, levantamento US$ 0.06; por modelo: opus US$ 52.76,
  sonnet US$ 45.87, haiku US$ 1.77; delegação 89.7% das chamadas (meta 50%); lote 78.1% das respostas com uma
  ferramenta (meta abaixo de 60% violada); 146 erros, cerca de 11M de contexto desperdiçado; a sessão principal
  responde por 99% do custo.
- **Ao dono (o que fica aberto):** os 6 pontos da `## Conferência`: a D17 deixa passar `.*` antes de `[` e
  `cat <plano> | grep`; o `--donos` fail-open; o parágrafo `MONTAGEM:` do juiz.md fora do texto decidido; o AC-1507
  item 2 impreciso; o teto "até 19 linhas"; o -4 e o -6, que ganharam o `depois:` do dono em 9f77af9 e agora dão
  `plano ok` no validador. E as notas do condutor: o AC-1505 aceita o ponteiro "a triagem e o registro estão em
  spec/_fontes/juiz.md" sem o conteúdo; o juiz.md não diz qual nível da triagem (Crítico, Importante, Menor) é
  BLOQUEIA, CORRIGE e NOTA; `spec/_fontes/juiz.md` não tem linha nas cópias diretas do ATUALIZAR.md; a entrada do
  CHANGELOG do 051226-7 saiu sem o sufixo `(plano 051226-7)` que as outras têm.

Roteamento: leve 6, pleno 3; subidas: nenhuma; custo por executor: mecanico US$ 1.71, levantamento US$ 0.06, pleno US$ 33.57, general-purpose US$ 6.45 (medidor, histórico inteiro da sessão, não só a fase; o custo só desta fase não foi separado).

ci: 07/12/2026 · e60c000 · run 47836777602 · ubuntu-22.04 (3.8) verde, ubuntu-24.04 (3.12) verde, macos-15 (3.12) verde na repetição (a primeira tentativa não teve runner macOS por falta de capacidade do GitHub; 22 min, abaixo do teto de 40)

O CI das três células confirma a correção do assumir.test.sh no macOS (c54d2de); as rodadas 47813641942 (teto de 20 min) e 47822449442 (awk do macOS) ficam para trás.
