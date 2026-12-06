# Os juízes do prumo: a regra que só existia na sessão do dono vira peça, levada a quem instala

> **Decisão do dono, 06/12/2026: a regra dos juízes é o contraditório proporcional ao risco e feito perto da execução, não o painel completo sempre. Na vez deste plano, D5 a D7 se reescrevem por ela, e a conferência dele segue a mesma regra.**
>
> 05/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> depois: 051226-2-frentes-sem-brecha (pelo texto: o campo `depois:` só passa a existir na T-910 dele. Este plano escreve a
> skill, o roteamento, o mapa de modelos, o `maquina.json` e as peças geradas, que tarefas abertas do 051226-2 escrevem:
> `pecas/spec/SKILL.md`, `pecas/spec/templates/roteamento.md`, `instalador/modelos.py`, `manutencao/ligar-no-kit.py`,
> `maquina.json`, `tests/agentes.test.py`, `tests/manifesto.test.py`, `tests/modelos.test.py`, `tests/ligar-no-kit.test.py`,
> `manutencao/gerar-agentes.py`, `docs/DOCUMENTACAO.md`, `ATUALIZAR.md`, `CHANGELOG.md` e `CLAUDE.md`) ·
> o [051226-4](051226-4-o-contrato-depois-da-aprovacao.md) (T-1101 a T-1103) e o [051226-6](051226-6-o-guia-de-quem-executa.md)
> (T-1405, T-1406 e T-1407) escrevem parte dos mesmos arquivos (`SKILL.md`, `roteamento.md`, `revisao-fechamento.md`,
> `DOCUMENTACAO.md`, `CHANGELOG.md`): a ordem entre os três é do dono. Recomendação: este plano roda primeiro, porque a
> conferência dos outros dois já usa o painel que ele instala, e os dois declaram o `depois:` deles ·
> Pedido do dono em 05/12/2026: os juízes são regra do prumo, levada a quem o instala, e funcionam como nesta sessão
> ("não economize juízes isentos céticos sem bajulação algorítmica para conferir esses planos").

## Contexto

**O problema, medido em 05/12/2026.** No que o prumo instala, o juiz é uma frase, e nenhuma peça o faz existir:

- `pecas/spec/SKILL.md:160` fecha o passo de revisão com "Sem segunda opinião: o contraditório é dos juízes do nível da
  tarefa", e `pecas/spec/templates/revisao-fechamento.md:4-5` repete a frase. Nenhum dos dois diz quem são os juízes, que
  nível é "o da tarefa", o que recebem nem o que devolvem.
- `manutencao/agentes/` tem `etapa`, `levantamento`, `mecanico`, `navegador` e `pleno`, e mais nada
  (`ls manutencao/agentes`). `pecas/claude/agents/` e `pecas/opencode/agents/` não têm juiz.
- `pecas/spec/templates/roteamento.md` não cita o juiz (`grep -n -i 'juiz' pecas/spec/templates/roteamento.md` dá 0; o
  `juízo` da linha 55 é de outra coisa).
- A regra mora fora do que o projeto recebe: no `CLAUDE.md:11-12` do próprio kit ("Juiz só para desenho novo ou trava,
  com escopo e teto de turnos. Achado sem prova ... não conta"), na D9 de
  [041226-4-otimizacao-pela-f0.md](041226-4-otimizacao-pela-f0.md) (`:54-66`: a escada por nível, "sem bajulação", "sem cota",
  "achado só com prova"), nas seções `## Conferência` do [051226-1](051226-1-orientar-o-uso.md) (`:369`) e do
  [051226-2](051226-2-frentes-sem-brecha.md) (`:1475` e `:1495`), e na memória da sessão do dono. Nada disso vai a um
  projeto instalado, e a memória não vai nem a outra máquina.
- Houve parecer anterior, [041226-juizes-e-arquitetura.md](041226-juizes-e-arquitetura.md) (aprovado em 04/12/2026), que
  propôs a peça `juiz` com `model: inherit` (seção 5, `:105-148`) e o `"juiz": ()` no `DESCE` do `trava-pleno`. A peça
  nunca entrou. Este plano a faz entrar e **muda uma decisão dele**: com `model: inherit` o juiz roda no modelo de quem o
  chamou, o do autor, e a regra de hoje é o contrário (D3). A decisão do `"juiz": ()` fica.

**O que esta sessão praticou e este plano fixa** (D1 a D9, pedidos pelo dono): juiz isento, achado com prova, modelo
diferente do autor, uma lente por juiz, a escada por risco, o juiz cruzado, a triagem, o registro no plano e as peças.

## Fora de escopo

- **Executar o painel nos planos que já existem.** A conferência do 051226-2, do 051226-4, do 051226-5 e do 051226-6 é da
  sessão do dono, e ela passa a usar a peça que este plano instala.
- **Barrar `Bash` do juiz que escreve.** `trava-escrita.py` já cobre o que cobre (e o 051226-2 a estende na T-915), mas a
  garantia de que o juiz "nunca edita nem commita" é o contrato da peça: sem `Edit` e sem `Write` nas ferramentas, a regra
  no corpo e a triagem da sessão. Quem prova é o teste do `tools`/`permission`, não o comportamento do modelo (D16).
- **O painel automático.** A sessão decide quando chamar (D5); nenhum hook dispara juiz.
- **Medidor.** `medir-consumo.py` já separa o custo por tipo de agente (o `agentType` de cada subagente); as linhas
  `AGENTE juiz-forte` e `AGENTE juiz-medio` aparecem sem mudança. Não se mexe no medidor.
- **O validador do plano.** Não confere a seção `## Conferência`: o formato dela é regra da skill, congelada por teste (D8).
- **O parecer de 04/12/2026** não é reescrito: este plano o cita e diz o que muda.

## Decisões

Decisões fechadas pelo dono em 05/12/2026 (D1 a D9), com o que o plano acrescenta em cada uma; as escolhas do plano que o
dono precisa conferir vêm depois, de D10 em diante.

- **D1. Isenção.** O juiz recebe o plano (ou o diff) e uma lente, nunca a conclusão do autor nem a de outro juiz. É cético
  e sem bajulação. Não tem cota: não precisa achar nada, mas "nada achado" lista o que conferiu (linha `CONFERIDO:`). Só
  lê: pode provar em cópia numa pasta temporária, e nunca edita nem commita.
- **D2. Prova.** Achado sem prova (`arquivo:linha`, ou comando e saída) não conta e é dispensado com o motivo (linha
  `DISPENSADO:`). O retorno tem formato fixo: até **6** achados (D11), cada um em até 3 linhas
  `BLOQUEIA|CORRIGE|NOTA · prova · problema · correção`, e a última linha é `VEREDITO: fecha|não fecha`. `fecha` só sem
  `BLOQUEIA` e sem `CORRIGE`. Tem teto de turnos: no teto, devolve o que tem, com `LIMITE: <o que ficou sem conferir>` e
  `VEREDITO: não fecha`.
- **D3. Modelo diferente do autor.** Quem escreveu no degrau médio ou abaixo é julgado no forte, e quem escreveu no forte é
  julgado no médio. Como vale em cada runtime está em D10 (dois agentes por runtime, o modelo é o do frontmatter).
- **D4. Lentes diferentes, uma por juiz.** `coerência e execução`; `trava, segurança e concorrência`; `o leitor novo ou o
  humano real`; `a medida e os números`; `regressão` (esta roda a suíte do que mudou numa cópia em pasta temporária, como o
  "caçador de regressão" da D9 do 041226-4). Os juízes de um painel rodam em paralelo, na mesma resposta.
- **D5. A escada.** Desenho novo tem um juiz ou mais; trava e segurança, dois ou mais; direção do produto, três ou mais.
  Na conferência de plano, antes de ele ir ao dono para aprovar, o painel não se economiza: uma lente por risco do plano.
  Emenda que soma critérios a um plano aprovado fecha de novo com juízes. Mecânica e padrão conhecido: nenhum juiz.
- **D6. O juiz cruzado.** Depois do painel, um juiz novo recebe só os achados, sem saber quem os trouxe nem se foram
  aceitos. Reproduz cada um pela prova e o marca `CONFIRMADO` ou `REFUTADO`, com a prova da refutação.
- **D7. A triagem é da sessão.** O confirmado se corrige (crítico e importante antes de seguir; o menor vira uma linha em
  `spec/estado.md`); o errado se rebate com argumento; a decisão do dono vira pergunta ao dono. Depois das correções roda
  um juiz de fechamento, até `fecha`, com teto de **3** rodadas (D11). O que sobrar vai ao dono. `BLOQUEIA` é o crítico,
  `CORRIGE` o importante e `NOTA` o menor, a mesma tabela de "O passo de revisão" (`SKILL.md:164-171`).
- **D8. O registro.** Cada rodada grava no plano uma seção `## Conferência` (ou `## Conferência da emenda N`) com os
  juízes, a lente, o modelo, a contagem por severidade e o que foi aceito, rebatido ou levado ao dono.
- **D9. As peças.** O agente `juiz` só de leitura (fonte em `manutencao/agentes/`, cabeçalho nos dois runtimes e as
  geradas), os modelos de prompt `juiz.md` e `juiz-cruzado.md` em `pecas/spec/templates/` (só o `<...>` se preenche, como
  o `revisao-fechamento.md`), a seção da skill que diz quando o painel roda (antes da aprovação, na emenda, na trava, no
  fechamento), a escada no `roteamento.md`, o registro no `maquina.json` e nos testes de manifesto e de modelos, e a
  documentação.
- **D10. Dois agentes por runtime, e o `model` por disparo fica de fora.** `juiz-forte` e `juiz-medio`, o mesmo corpo, o
  cabeçalho muda só o nome, a descrição e o modelo. O modelo é o do frontmatter, que o instalador grava pelo papel, nos dois
  runtimes (`instalador/modelos.py:46-52`):

  | Agente | Claude Code | OpenCode |
  |---|---|---|
  | `juiz-forte` | papel `principal` (`<MODELO_PRINCIPAL>`, o forte) | papel `pleno` (`<MODELO_PLENO>`, o forte) |
  | `juiz-medio` | papel `pleno` (`<MODELO_PLENO>`, o médio) | papel `principal` (`<MODELO_PRINCIPAL>`, o médio) |

  A escolha é por agente: autor no degrau médio ou abaixo, `juiz-forte`; autor no forte, `juiz-medio`. No Claude Code o
  `Agent` aceita `model` por disparo, mas o `roteamento.md:86` manda não usar (o degrau já decide, e um alias fixo
  `opus`/`sonnet` ignora o modelo que o projeto configurou, inclusive o de gateway); no OpenCode o `task` não tem `model`, o
  modelo é o do agente. Um mecanismo só nos dois, com o modelo gravado pelo instalador e conferível por `grep model:`.
  **Muda o `model: inherit` do parecer de 04/12/2026** (ver Contexto).
- **D11. Números.** Até 6 achados por juiz (o 041226 deixou os BLOQUEIA e CORRIGE sem teto, porque o juiz 2 achou 6
  bloqueios reais; 6 cabe esse caso e o formato fecha em no máximo 19 linhas). Teto de 30 turnos no frontmatter do juiz
  (`maxTurns: 30` no Claude Code, `steps: 30` no OpenCode) e de 20 no prompt do cruzado e do fechamento. Até 3 rodadas de
  fechamento. `effort: high` no Claude Code, o mesmo do `pleno`.
- **D12. Um corpo, dois agentes, no gerador.** `manutencao/gerar-agentes.py` deriva o nome da saída do nome do `.md`
  (`:57-69` e `:72-81`). Para não manter dois corpos que derivam, o gerador ganha uma tabela explícita
  `CORPO_COMPARTILHADO = {"juiz-forte": "juiz", "juiz-medio": "juiz"}`: o corpo é `juiz.md`, e `juiz.md` sozinho não gera
  saída (não tem cabeçalho). Os outros agentes não mudam.
- **D13. Sem degrau para diferir, o juiz não é isento de modelo.** Se o `principal` e o `pleno` resolvem para o mesmo
  modelo, `juiz-forte` e `juiz-medio` ficam iguais. O instalador avisa (frase em T-1504), e a sessão registra
  `modelo: igual ao do autor` na `## Conferência` e leva o ponto ao dono: a lente continua diferente, o modelo não.
- **D14. Quem chama.** O painel é da sessão principal (e do condutor, no Claude Code). O juiz não chama ninguém: o
  `trava-pleno` ganha `"juiz-forte": ()` e `"juiz-medio": ()` no `DESCE` (`trava-pleno.py:29`), com o molde do caso
  `trava-pleno.test.py:92`. O `pleno` não chama o juiz: a regra de subir só pela sessão já barra
  (`alvo not in DESCE[chamador]`). No OpenCode a `etapa` não tem `juiz` no `permission.task` e fica como está.
- **D15. A ordem com os outros planos.** O `depois:` é do 051226-2, que é dono da skill, do roteamento, do mapa de modelos
  e do `maquina.json` até concluir. O 051226-4 e o 051226-6 escrevem parte dos mesmos arquivos de texto; a ordem entre os
  três é do dono (cabeçalho). Este plano não toca `verificar-plano.sh`, `prompts.sh`, `frentes/` nem `etapa`/`condutor`,
  que são deles.
- **D16. O limite honesto da leitura.** `Bash` escreve. O `tools:` do Claude Code e o `permission` do OpenCode tiram
  `Edit` e `Write` (o teste prova); "nunca edita nem commita" no `Bash` é contrato do corpo e triagem da sessão, como o
  parecer de 04/12/2026 já dizia (seção 5).

## Texto decidido

Os testes congelam **uma frase por regra**, por regex tolerante à redação, e trazem um mutante por regra (a frase trocada
reprova a regra). Texto que o executor escreve, sem mudar o sentido:

**O corpo do juiz (`manutencao/agentes/juiz.md`), seções `## Fonte de verdade`, `## Regras` e `## Retorno`** (T-1501).
Começa com a nota do OpenCode dos outros corpos e `# <NOME DO PROJETO> — Juiz`. As regras, uma frase fixa cada:

1. **Isenção:** "Você recebe o plano (ou o diff) e uma lente. Nunca a conclusão do autor nem a de outro juiz: se o prompt
   trouxer uma, ignore-a e diga no retorno."
2. **Ceticismo:** "Seja cético e sem bajulação: não elogie, não concorde por educação, não tem cota. Não precisa achar
   nada; 'nada achado' lista o que conferiu, na linha `CONFERIDO:`."
3. **Só leitura:** "Só leia. Prove em cópia numa pasta temporária; nunca edite nem commite."
4. **Prova:** "Achado sem prova (`arquivo:linha`, ou comando e saída) não conta: vai em `DISPENSADO:` com o motivo."
5. **Escopo:** "Leia o que o prompt cita e o que precisar para provar um achado; não varra o repositório."
6. **Teto:** "No teto de turnos, devolva o que tem, com `LIMITE:` e `VEREDITO: não fecha`."
7. **Nada fora da lente:** "O que fugir da lente vai a `NOTA`, no máximo uma linha."

`## Retorno`, no formato do painel (até 19 linhas):

```
CONFERIDO: o que leu e provou, numa linha
<BLOQUEIA|CORRIGE|NOTA> · <arquivo:linha, ou comando e saída> · <problema> · <correção mínima>   (até 3 linhas por achado, até 6 achados)
DISPENSADO: <achado sem prova>, <motivo>   (se houver)
LIMITE: <o que ficou sem conferir>   (só no teto)
VEREDITO: fecha | não fecha
```

e, no formato do cruzado (prompt `juiz-cruzado.md`), no lugar do painel:

```
<CONFIRMADO|REFUTADO> · <id do achado> · <a prova que reproduziu, ou a prova da refutação>   (uma por achado)
CRUZADO: <n> confirmados, <m> refutados
```

**Os cabeçalhos** (T-1502). Claude Code, `manutencao/agentes/frontmatter/claude/juiz-forte.yml`: `name: juiz-forte`, a
`description` "Juiz isento do <NOME DO PROJETO>, no degrau forte, para julgar o que o degrau médio ou abaixo escreveu. Só
lê; recebe o plano ou o diff e uma lente e devolve achados com prova e um veredito. Não usar para escrever, corrigir nem
decidir.", `model: <MODELO_PRINCIPAL>`, `effort: high`, `maxTurns: 30` e `tools: Read, Grep, Glob, Bash`. O `juiz-medio`
muda o nome, "no degrau médio, para julgar o que o forte escreveu" e `model: <MODELO_PLENO>`. OpenCode: `mode: subagent`,
`steps: 30`, `temperature: 0.1`, `permission:` com `edit`, `write`, `task` e `webfetch` em `deny`, `color`, e o `model` da
tabela da D10. Sem "use proactively" na descrição: o juiz é chamado pela sessão, não por inferência.

**A seção "Os juízes" da skill** (T-1506), `###` depois de "O passo de revisão" (`SKILL.md:154-171`) e antes de
`## Manter a spec verdadeira` (`:173`), com parágrafos de abertura em negrito, para o teste achar cada um por
`paragrafo(...)` (molde `tests/skill-spec.test.py:84-90`):

- **`**Quando o painel roda.**`** Antes de o plano ir ao dono para aprovar (o painel não se economiza: uma lente por risco
  do plano), na emenda que soma critérios a plano aprovado, na trava e na segurança, e no fechamento da fase.
- **`**A escada.**`** Aponta a tabela do `roteamento.md` e diz o mínimo por nível (D5).
- **`**O modelo do juiz.**`** Autor no degrau médio ou abaixo, `juiz-forte`; autor no forte, `juiz-medio`; sem `model` por
  disparo (D3 e D10); modelos iguais, `modelo: igual ao do autor` e ao dono (D13).
- **`**O prompt.**`** `spec/_fontes/juiz.md`, preenchido só no `<...>`: o plano ou o diff, a lente, o teto. Nunca a conclusão
  do autor nem a de outro juiz. Painel em paralelo, na mesma resposta.
- **`**O cruzado e a triagem.**`** D6 e D7, com a tabela de severidade de "O passo de revisão".
- **`**O registro.**`** `## Conferência` (ou `## Conferência da emenda N`), com o formato da D8, uma linha por juiz:
  `<lente> · <modelo> · <n> BLOQUEIA, <n> CORRIGE, <n> NOTA`, e as linhas `Aceitos:`, `Rebatidos:` e `Ao dono:`; o fechamento,
  `Fechamento: <modelo> · fecha|não fecha · rodada <n>`.

A frase de `SKILL.md:160` ("Sem segunda opinião: o contraditório é dos juízes do nível da tarefa") passa a "Sem segunda
opinião aqui: o contraditório é dos juízes, em "Os juízes"", e o `revisao-fechamento.md:4-5` a mesma troca.

**O `roteamento.md`** (T-1506): um parágrafo `**Juízes.**` depois do parágrafo do esforço do executor (`:86`), com a tabela
da escada e as cinco lentes, e a exceção da linha `:86`: o `model` por disparo segue proibido, e o juiz é o único executor
em que a sessão escolhe, pelo agente.

**Os dois modelos de prompt** (T-1503), no molde de `revisao-fechamento.md` (nota de abertura, parágrafo preenchível,
bloco de retorno):

- `juiz.md`: "Julgue `<o plano em docs/plans/... ou o diff git diff ...>` pela lente `<lente>`. Só leia: não edite nem
  commite. Fonte: `<arquivo:linha dos trechos que o plano cita>`. O teto é de `<N>` turnos. Retorno no formato do painel."
- `juiz-cruzado.md`: "Reproduza cada achado abaixo pela prova dele e marque `CONFIRMADO` ou `REFUTADO`. Você não sabe quem os
  trouxe nem se foram aceitos; refutar exige a prova da refutação (comando e saída, ou `arquivo:linha`). Achados: `<lista,
  um por linha: id · prova · problema>`. O teto é de 20 turnos. Retorno no formato do cruzado."

**O aviso do instalador** (T-1504): `aviso: %s: o mesmo modelo no principal e no pleno (%s): o juiz-forte e o juiz-medio
ficam iguais, e o juiz roda no modelo do autor; corrigir com --modelo %s:principal=ID ou --modelo %s:pleno=ID`.

**O CHANGELOG** (T-1507), em `## Não lançado` (`CHANGELOG.md:7`): "**Os juízes do prumo.** Dois agentes de leitura, `juiz-forte` e
`juiz-medio`, o painel por lente, o juiz cruzado, a escada por risco e o registro `## Conferência` no plano: a regra que só
existia nas sessões do kit agora vem com a instalação. Projeto já instalado: o `atualizar` copia os agentes e os dois modelos de
prompt, e o modelo de cada juiz se grava com `prumo instalar --etapa modelos`."

## Critérios de aceite

#### AC-1500 — O juiz é isento, cético, só lê e prova o que acha
- Então o corpo diz que o juiz recebe o plano (ou o diff) e uma lente, e nunca a conclusão do autor nem a de outro juiz
- E diz que é cético, sem bajulação e sem cota, e que "nada achado" lista o que conferiu
- E diz que só lê, prova em cópia numa pasta temporária e nunca edita nem commita
- E diz que achado sem prova é dispensado com o motivo
- E o retorno é de até 6 achados de 3 linhas, termina em `VEREDITO: fecha|não fecha`, e no teto devolve `LIMITE:` e `não fecha`

Verificação:
1. `python3 tests/juiz.test.py | grep -q '^ok     isenção: recebe o plano ou o diff e uma lente'`
2. `python3 tests/juiz.test.py | grep -q '^ok     ceticismo: sem bajulação, sem cota'`
3. `python3 tests/juiz.test.py | grep -q '^ok     só leitura: prova em cópia temporária'`
4. `python3 tests/juiz.test.py | grep -q '^ok     prova: achado sem prova é dispensado com o motivo'`
5. `python3 tests/juiz.test.py | grep -q '^ok     formato: até 6 achados de 3 linhas e o VEREDITO'` e `python3 tests/juiz.test.py | grep -c '^ok     mutação: ' ` dá 7 ou mais

#### AC-1501 — Dois agentes por runtime, só de leitura, com o modelo do frontmatter
- Então o gerador faz `juiz-forte` e `juiz-medio` de um corpo só, e as quatro peças batem com a fonte
- E nenhum cabeçalho dá `Edit` nem `Write` ao juiz, e o teto de turnos é 30 nos dois runtimes
- E o modelo de cada um é o do papel da D10: no Claude Code `principal` e `pleno`, no OpenCode `pleno` e `principal`

Verificação:
1. `python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py | grep -q '^ok     gerador: um corpo compartilhado gera dois agentes'`
2. `python3 tests/juiz.test.py | grep -q '^ok     cabeçalhos: sem Edit nem Write, teto de 30 turnos, nos dois runtimes'`
3. `python3 tests/juiz.test.py | grep -q '^ok     cabeçalhos: o modelo de cada juiz é o do papel da D10'`

#### AC-1502 — Os dois modelos de prompt se preenchem só no `<...>`
- Então `juiz.md` traz o plano ou o diff, a lente e o teto como `<...>`, e nada além disso se preenche
- E `juiz-cruzado.md` recebe só os achados, sem quem os trouxe nem se foram aceitos, e pede a prova da refutação
- E os dois dizem o formato de retorno e o teto de turnos

Verificação:
1. `python3 tests/juiz-prompts.test.py | grep -q '^ok     juiz.md: o plano ou o diff, a lente e o teto são os `<...>`'`
2. `python3 tests/juiz-prompts.test.py | grep -q '^ok     juiz-cruzado.md: só os achados, sem autoria nem aceite, e a prova da refutação'`
3. `python3 tests/juiz-prompts.test.py | grep -q '^ok     os dois dizem o formato de retorno e o teto'` e `python3 tests/juiz-prompts.test.py | grep -c '^ok     mutação: '` dá 4 ou mais

#### AC-1503 — O modelo do juiz difere do autor, nos dois runtimes, e o instalador o grava
- Então o mapa do instalador dá a cada juiz o papel da D10 nos dois runtimes, e `ligar-no-kit.py` os monta no `.claude/` do kit
- E o `modelos.aplicar` grava o modelo de cada juiz pelo papel, sem tocar no que o projeto escreveu
- E o instalador avisa quando o `principal` e o `pleno` são o mesmo modelo
- E a skill e o roteamento dizem: autor no degrau médio ou abaixo, `juiz-forte`; autor no forte, `juiz-medio`; sem `model` por disparo

Verificação:
1. `python3 tests/modelos.test.py | grep -q '^ok     papéis: os juízes seguem a tabela da D10 nos dois runtimes'` e `python3 tests/ligar-no-kit.test.py | grep -q '^ok     monta os juízes'`
2. `python3 tests/modelos.test.py | grep -q '^ok     aplicar: cada juiz recebe o modelo do seu papel'`
3. `python3 tests/modelos.test.py | grep -q '^ok     aviso: o mesmo modelo no principal e no pleno iguala os juízes'`
4. `python3 tests/juiz-regra.test.py | grep -q '^ok     o modelo do juiz: forte para o autor médio, médio para o forte, sem model por disparo'`

#### AC-1504 — A escada e as lentes estão no roteamento e na skill
- Então o roteamento tem a escada: nenhum juiz na mecânica, um ou mais no desenho novo, dois ou mais na trava e segurança, três ou mais na direção do produto
- E a conferência de plano antes da aprovação não se economiza (uma lente por risco) e a emenda que soma critérios fecha de novo com juízes
- E as cinco lentes estão nomeadas, e o painel roda em paralelo

Verificação:
1. `python3 tests/juiz-regra.test.py | grep -q '^ok     escada: nenhum, um ou mais, dois ou mais, três ou mais'`
2. `python3 tests/juiz-regra.test.py | grep -q '^ok     o painel antes da aprovação e a emenda fecham de novo com juízes'`
3. `python3 tests/juiz-regra.test.py | grep -q '^ok     as cinco lentes, em paralelo'` e `python3 tests/juiz-regra.test.py | grep -c '^ok     mutação: '` dá 8 ou mais

#### AC-1505 — O cruzado, a triagem e o registro estão na skill
- Então o juiz cruzado recebe só os achados e marca cada um `CONFIRMADO` ou `REFUTADO`, com a prova da refutação
- E a triagem é da sessão: o confirmado se corrige, o errado se rebate com argumento e a decisão do dono vira pergunta
- E o juiz de fechamento roda até `fecha`, com teto de 3 rodadas, e o que sobrar vai ao dono
- E cada rodada grava `## Conferência` (ou `## Conferência da emenda N`) com juízes, lente, modelo, contagem e o destino de cada achado

Verificação:
1. `python3 tests/juiz-regra.test.py | grep -q '^ok     o cruzado: só os achados, confirmado ou refutado com a prova'`
2. `python3 tests/juiz-regra.test.py | grep -q '^ok     a triagem: corrige, rebate com argumento ou pergunta ao dono'`
3. `python3 tests/juiz-regra.test.py | grep -q '^ok     o fechamento: até fecha, no máximo 3 rodadas'`
4. `python3 tests/juiz-regra.test.py | grep -q '^ok     o registro: ## Conferência com juízes, lente, modelo, contagem e destino'`

#### AC-1506 — A peça chega ao projeto: manifesto, instalação e atualização
- Então o `maquina.json` copia os quatro agentes (instância, com as lacunas de cada peça) e os dois modelos de prompt (`spec/_fontes/`)
- E os testes de manifesto, de cópias e de instalação conferem os seis destinos novos
- E o roteiro `ATUALIZAR.md` lista os quatro agentes entre as peças que podem faltar

Verificação:
1. `python3 tests/manifesto.test.py && python3 tests/lacunas.test.py && python3 tests/juiz.test.py | grep -q '^ok     manifesto: os quatro agentes e as lacunas de cada um'`
2. `python3 tests/instalar-copias.test.py && sh tests/instalacao.test.sh | grep -q 'instância no lugar: .claude/agents/juiz-forte.md'`
3. `python3 tests/juiz-regra.test.py | grep -q '^ok     ATUALIZAR.md: os quatro juízes na lista de peças que podem faltar'`

#### AC-1507 — O juiz não chama ninguém
- Então o `trava-pleno` barra o `juiz-forte` e o `juiz-medio` ao chamar qualquer agente
- E o `pleno` continua sem poder chamar o juiz

Verificação:
1. `python3 pecas/claude/hooks/trava-pleno.test.py | grep -q 'o juiz-forte não chama ninguém'` e `python3 pecas/claude/hooks/trava-pleno.test.py | grep -q 'o juiz-medio não chama ninguém'`
2. `python3 pecas/claude/hooks/trava-pleno.test.py | grep -q 'o pleno não chama o juiz'`

#### AC-1508 — A regra está escrita onde o projeto lê, e sai da memória da sessão do dono
- Então `DOCUMENTACAO.md`, `COMO-REPLICAR.md`, `ATUALIZAR.md` e o `CHANGELOG.md` dizem os dois agentes, o painel, o cruzado, a escada e o registro
- E o `CLAUDE.md` do kit aponta a peça no lugar da regra solta, e diz que o painel de plano não se economiza
- E depois que a peça entrar na `desenv`, a regra sai da memória da sessão do dono (seção `## Fechamento`)

Verificação:
1. `python3 tests/juiz-regra.test.py | grep -q '^ok     a documentação: os dois agentes, o painel, o cruzado, a escada e o registro'`
2. `python3 tests/juiz-regra.test.py | grep -q '^ok     CLAUDE.md: aponta a peça e não economiza o painel de plano'`
3. `grep -c 'memória' docs/plans/051226-7-os-juizes-do-prumo.md` dá 1 ou mais, e o passo `## Fechamento` é feito pela sessão do dono

## Fechamento

Passos do fim do plano, que a sessão conduz (não são tarefas do grafo, porque tocam fora do repositório):

1. `sh testar.sh` verde, `python3 manutencao/ligar-no-kit.py` para montar os juízes no `.claude/` do kit, e `python3
   pecas/claude/medir-consumo.py` (as linhas `AGENTE juiz-forte` e `AGENTE juiz-medio` aparecem quando houver painel).
2. Conferir este plano no painel que ele instala (a sessão do dono, no modelo do degrau diferente do autor do plano), e
   gravar a `## Conferência` abaixo.
3. **Depois que a peça entrar na `desenv`, a regra sai da memória da sessão do dono.** A sessão apaga da memória os arquivos
   que a peça e a skill passaram a guardar (`review-com-agente-juiz.md` e, se for só a regra do juiz,
   `proposta-conferida-no-codigo.md`; o dono confere qual é qual) e as linhas deles no `MEMORY.md`, e deixa um ponteiro:
   "os juízes são regra do prumo: `pecas/spec/SKILL.md`, seção Os juízes". Regra duplicada na memória e na peça deriva em
   silêncio, como a doc diz.

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 8 tarefas em 4 etapas; a etapa 1 abre o gerador, o corpo do juiz e a trava (arquivos disjuntos); a skill e a doc esperam o corpo e os modelos de prompt, e a doc é a última, porque descreve o que as outras escrevem

### T-1500 — O gerador faz dois agentes de um corpo só [pendente]
- refs: AC-1501
- depende: -
- escreve: manutencao/gerar-agentes.py, tests/agentes.test.py
- possui: -
- le: -
- contexto: D12; manutencao/gerar-agentes.py:57-69 (`gerar` lê `nome + ".md"`) e :72-81 (`saidas` lista os `.md`); o molde do caso é tests/agentes.test.py:36-46, com `gerar.FONTE` trocado por uma fonte temporária com `corpo.md` e dois cabeçalhos de runtime; o count de tests/agentes.test.py:36 ("9 cópias") não muda aqui, é da T-1502
- prova: `CORPO_COMPARTILHADO` existe e vale só para as chaves dele; com a fonte temporária, o gerador faz as duas saídas do mesmo corpo e não faz saída do corpo sem cabeçalho; os 9 agentes de hoje saem iguais (`--verificar` sai 0); mutante: sem a tabela, o caso do corpo compartilhado falha
- verifica: python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py
- executor: mecanico
- decidir: -

### T-1501 — O corpo do juiz e as regras de isenção, prova e formato congeladas [pendente]
- refs: AC-1500
- depende: -
- escreve: manutencao/agentes/juiz.md, tests/juiz.test.py
- possui: formato-do-juiz
- le: -
- contexto: D1, D2, D6, D11, D16 e o texto decidido do corpo (as sete regras e os dois formatos de retorno); o molde do corpo é manutencao/agentes/levantamento.md (nota do OpenCode, ## Fonte de verdade, ## Regras de execução, ## Retorno); o molde do teste é tests/etapa.test.py:20-60 (`ler`, `conferir`, mutação por `replace`) e tests/agentes.test.py:111-118 (campos na ordem); o teste lê só `manutencao/agentes/juiz.md` nesta tarefa, as geradas são da T-1502
- prova: os cinco casos do AC-1500, cada um com a frase da regra e seu mutante (a frase trocada reprova a regra): isenção, ceticismo, só leitura, prova, formato (com o VEREDITO, o LIMITE e o cruzado); sete mutantes ao todo
- verifica: python3 tests/juiz.test.py
- executor: pleno
- decidir: pergunta: cada regra se congela por frase fixa | por regex tolerante à redação, de modo que o teste reprove a regra trocada e não a vírgula

### T-1502 — Os cabeçalhos, as quatro peças geradas e o que o teste de agentes espera [pendente]
- refs: AC-1501, AC-1506
- depende: T-1500, T-1501
- escreve: manutencao/agentes/frontmatter/claude/juiz-forte.yml, manutencao/agentes/frontmatter/claude/juiz-medio.yml, manutencao/agentes/frontmatter/opencode/juiz-forte.yml, manutencao/agentes/frontmatter/opencode/juiz-medio.yml, pecas/claude/agents/juiz-forte.md, pecas/claude/agents/juiz-medio.md, pecas/opencode/agents/juiz-forte.md, pecas/opencode/agents/juiz-medio.md, tests/agentes.test.py, tests/juiz.test.py
- possui: -
- le: -
- contexto: D10, D11, D12 e o texto decidido dos cabeçalhos; o corpo `manutencao/agentes/juiz.md` e o formato de retorno são da T-1501, que esta depende (o arquivo `tests/juiz.test.py` é dela); os moldes são manutencao/agentes/frontmatter/claude/levantamento.yml e frontmatter/opencode/navegador.yml (permission com edit, write, task e webfetch em deny); a geração é `python3 manutencao/gerar-agentes.py`, nunca à mão; tests/agentes.test.py:36 ("9 cópias") passa ao número de hoje mais 4 (confira o valor com `grep -n 'len(mapa)' tests/agentes.test.py`: 13 sem o condutor do 051226-2, 15 com ele), e as linhas :111-118 (formato `## Retorno` com 15 linhas e os campos STATUS...) e :121 (regra a, "Nada fora do critério" e "vai a `RESTA`") passam a pular `juiz-forte` e `juiz-medio`, que têm o formato do painel e têm o caso próprio em tests/juiz.test.py
- prova: o gerador faz as quatro peças e `--verificar` sai 0; os juízes não têm Edit nem Write, têm teto 30, e o modelo de cada um é o da tabela da D10 nos dois runtimes; o manifesto do teste de agentes está no número novo; mutante: `Edit` somado ao `tools` do juiz reprova o caso
- verifica: python3 manutencao/gerar-agentes.py && python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py && python3 tests/juiz.test.py
- executor: mecanico
- decidir: -

### T-1503 — Os modelos de prompt juiz.md e juiz-cruzado.md [pendente]
- refs: AC-1502
- depende: T-1501
- motivo_depende: os dois prompts citam o formato de retorno do corpo do juiz, que a T-1501 define (contrato formato-do-juiz)
- escreve: pecas/spec/templates/juiz.md, pecas/spec/templates/juiz-cruzado.md, tests/juiz-prompts.test.py
- possui: -
- le: formato-do-juiz
- contexto: D1, D2, D6, D11 e o texto decidido dos dois prompts; o molde dos dois é pecas/spec/templates/revisao-fechamento.md inteiro (nota de abertura, parágrafo com `<...>`, bloco de retorno); o molde do teste é tests/etapa.test.py:192-196 (checa a entrada do manifesto) e tests/skill-spec.test.py:53-60 (lê o template); nesta tarefa o teste lê só os dois modelos, o manifesto é da T-1504
- prova: os três casos do AC-1502; mutantes: sem a lente entre os `<...>` do `juiz.md`, sem "só os achados" no cruzado, sem a prova da refutação e sem o teto reprovam cada um o seu caso
- verifica: python3 tests/juiz-prompts.test.py
- executor: mecanico
- decidir: -

### T-1504 — O manifesto, o mapa de modelos, o aviso e os testes de instalação [pendente]
- refs: AC-1503, AC-1506
- depende: T-1502, T-1503
- motivo_depende: o teste de manifesto confere que cada origem existe no kit, e as duas origens `spec/_fontes/` são os modelos de prompt que a T-1503 cria
- escreve: maquina.json, instalador/modelos.py, manutencao/ligar-no-kit.py, tests/manifesto.test.py, tests/modelos.test.py, tests/ligar-no-kit.test.py, tests/instalar-copias.test.py, tests/instalacao.test.sh, tests/juiz.test.py
- possui: -
- le: -
- contexto: D10, D13 e o texto do aviso; maquina.json:403 e :447 (as entradas da `etapa`, molde das quatro novas: sinal `claude` ou `opencode`, `executavel: false`, lacunas `<NOME DO PROJETO>` mais o `<MODELO_...>` do papel de cada agente) e :331 (a entrada de `revisao-fechamento.md`, molde das duas de `spec/_fontes/`, `lacunas: []`); instalador/modelos.py:46-52 (`AGENTES_POR_PAPEL`: quatro linhas novas pela tabela da D10) e :128 (`avisos`: soma o aviso, sem trocar os de hoje); manutencao/ligar-no-kit.py:36 (`AGENTES`, só o Claude: `juiz-forte` principal, `juiz-medio` pleno; se o 051226-2 a trocou pelo import do mapa, não há o que editar nela); tests/manifesto.test.py:43-60 (`COPIAS_PASSO_6`: seis linhas novas), tests/instalar-copias.test.py:19-27 (`HARNESS`), tests/instalacao.test.sh:91-97 (a lista de instâncias), tests/ligar-no-kit.test.py:56-65 (a lista montada e o modelo de cada agente), tests/modelos.test.py:111-141 (molde do caso de `aplicar` por papel); os casos novos têm os nomes do AC-1503 e do AC-1506; o caso do manifesto vai em tests/juiz.test.py, que a T-1502 deixou pronto
- prova: o manifesto copia os quatro agentes e os dois prompts; o mapa dá a cada juiz o papel da D10; `aplicar` grava o modelo pelo papel e preserva o que o projeto escreveu; o aviso sai com `principal` igual a `pleno`; mutante: o `juiz-forte` do Claude no papel `pleno` reprova o caso do mapa
- verifica: python3 tests/manifesto.test.py && python3 tests/lacunas.test.py && python3 tests/modelos.test.py && python3 tests/ligar-no-kit.test.py && python3 tests/instalar-copias.test.py && python3 tests/juiz.test.py && python3 tests/instalar.test.py
- executor: mecanico
- decidir: -

### T-1505 — O trava-pleno não deixa o juiz chamar ninguém [pendente]
- refs: AC-1507
- depende: -
- escreve: pecas/claude/hooks/trava-pleno.py, pecas/claude/hooks/trava-pleno.test.py
- possui: -
- le: -
- contexto: D14; pecas/claude/hooks/trava-pleno.py:29 (o `DESCE`; a docstring :4-18 diz que agente fora dele não é conferido) e o molde do caso, pecas/claude/hooks/trava-pleno.test.py:92 (`barra(agente="navegador", de="pleno", ...)`) e a função `barra` (:40-42)
- prova: o `juiz-forte` e o `juiz-medio` chamando qualquer agente saem 2 com "só se desce"; o `pleno` chamando o juiz sai 2 pelo mesmo motivo; mutante: sem as duas chaves novas no `DESCE`, o caso do juiz passa a sair 0 e reprova
- verifica: python3 pecas/claude/hooks/trava-pleno.test.py
- executor: mecanico
- decidir: -

### T-1506 — A skill, o roteamento e a revisão: quando o painel roda, a escada, o modelo, o cruzado, a triagem e o registro [pendente]
- refs: AC-1503, AC-1504, AC-1505
- depende: T-1501, T-1503
- motivo_depende: a skill cita os dois modelos de prompt (T-1503) e o formato de retorno do corpo (T-1501) pelo nome
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md, pecas/spec/templates/revisao-fechamento.md, tests/juiz-regra.test.py
- possui: escada-dos-juizes
- le: formato-do-juiz
- contexto: D3 a D8, D10, D11, D13 e o texto decidido da seção "Os juízes" e do parágrafo `**Juízes.**`; pecas/spec/SKILL.md:154-171 ("O passo de revisão", a tabela de severidade em :164-171) e :160 (a frase que muda), :173 (onde a seção nova termina); pecas/spec/templates/roteamento.md:86 (o parágrafo do esforço, depois do qual entra o `**Juízes.**`); pecas/spec/templates/revisao-fechamento.md:4-5 (a mesma frase); o molde do teste é tests/skill-spec.test.py:48-90 (`secao`, `paragrafo`) e :513-515 (o caso e a mutação do parágrafo `**A aprovação vira status.**`); o teste novo mora num arquivo próprio, porque o skill-spec.test.py é de outros planos
- prova: os doze casos dos AC-1503 (o do modelo do juiz), AC-1504 e AC-1505, cada um com mutante: sem "juiz-forte" para o autor médio, sem "sem `model` por disparo", sem a escada de três degraus, sem "uma lente por risco", sem a emenda, sem as lentes, sem "só os achados" no cruzado, sem "REFUTADO", sem "rebate com argumento", sem o teto de 3 rodadas, sem `## Conferência da emenda`, sem a contagem por severidade
- verifica: python3 tests/juiz-regra.test.py && python3 tests/skill-spec.test.py && python3 tests/etapa.test.py
- executor: pleno
- decidir: código não lido: em que linha do SPECIFY ou do PLAN a skill pede a aprovação ao dono (a frase `SKILL.md:46`, "Aprovar o plano aprova essa edição", é uma pista, não a regra), para pôr nela a frase que dispara o painel antes do pedido

### T-1507 — A documentação, o roteiro de atualização, o CLAUDE.md do kit e o CHANGELOG [pendente]
- refs: AC-1506, AC-1508
- depende: T-1504, T-1506
- motivo_depende: a doc descreve o que a T-1504 registra e o que a T-1506 escreve na skill
- escreve: docs/DOCUMENTACAO.md, COMO-REPLICAR.md, ATUALIZAR.md, CHANGELOG.md, CLAUDE.md, tests/juiz-regra.test.py
- possui: -
- le: -
- contexto: a escada e o texto da skill são da T-1506 (o arquivo `tests/juiz-regra.test.py` é dela); o texto decidido do CHANGELOG; ache cada trecho pela frase, não pela linha (as linhas de hoje: docs/DOCUMENTACAO.md:165 e :345 (a lista dos subagentes), :578-590 (a tabela dos papéis, linha nova `Juiz`), :1223 e :1238 (as peças copiadas) e :1815; COMO-REPLICAR.md:84-87 e :328-333; ATUALIZAR.md:92-100 (a lista `for alvo in`, uma linha por agente, no molde da `etapa`), :135 (a regex dos executores prometidos ganha `juiz-forte|juiz-medio`), :175 e :247; CHANGELOG.md:7); o `CLAUDE.md:11-12` troca a regra solta por "Juízes: a regra está na peça `juiz` e em `pecas/spec/SKILL.md` (Os juízes); no painel de plano, antes de o dono aprovar, não se economiza juiz, e achado sem prova não conta"; tests/etapa.test.py:278-300 lê a linha de lacunas do ATUALIZAR.md que começa por "| `.claude/agents/mecanico.md`": não mexer nessa linha, acrescentar uma linha nova para os juízes; os casos de doc vão em tests/juiz-regra.test.py, que a T-1506 deixou pronto
- prova: a documentação diz os dois agentes, o painel, o cruzado, a escada e o registro; o roteiro lista os quatro; o `CLAUDE.md` aponta a peça; o CHANGELOG tem a entrada em `## Não lançado`; `tests/etapa.test.py` segue verde; mutante: sem `juiz-forte` na lista do roteiro o caso reprova
- verifica: python3 tests/juiz-regra.test.py && python3 tests/etapa.test.py && python3 tests/manifesto.test.py && sh pecas/scripts/verificar-plano.sh docs/plans/051226-7-os-juizes-do-prumo.md
- executor: mecanico
- decidir: -
```

## Conferência

(a rodada deste plano entra aqui, pelo painel que ele instala: a sessão do dono confere antes de pedir a aprovação.)

## Execução

(vazia: o plano está `proposto`.)
