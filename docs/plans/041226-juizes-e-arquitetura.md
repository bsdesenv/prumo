# O juiz independente no prumo: o portão antes do código

> 04/12/2026 · kit `prumo` · parecer · status: concluído em 08/12/2026, entregue pelo 051226-7 (o par de juízes); o lembrete no aviso-plano não entrou e fica arquivado · branch `desenv`
> Relacionado: [o kit dono do código](031226-o-kit-dono-do-codigo.md), que recebeu a arquitetura e os nomes.
> Conferido pelo juiz 7 e, na seção 6 nova, pelo juiz 8. A seção 8 diz o que eles mudaram e o que ficou
> sem julgar.

## Resumo

- **O que os frameworks têm em comum:** um portão independente, só de leitura, com veredito, no limite
  entre planejar e implementar. O resto é mecânico ou proporcional ao risco.
- **O prumo já tem quase tudo isso.** Falta a peça do portão: hoje, nesse ponto, só há a autorrevisão do
  autor (`pecas/spec/SKILL.md:100-104`), antes do humano aprovar (`:106`).
- **A proposta tem cinco partes:**
  - um agente `juiz` como peça, sem lacuna;
  - uma frase na skill `spec`;
  - um lembrete no `aviso-plano`;
  - duas regras novas no validador, de custo zero;
  - uma seção de conferência curta no plano.

  O juiz roda só quando há desenho novo, começa como opcional, mostrado como recomendado, e é medido antes
  de entrar sem pergunta.
- **A arquitetura e os nomes foram para o plano do kit**, que o dono adotou: seção 2, "O código do
  prumo". Aqui fica o que a versão do juiz faz com eles (seção 6). O plano do kit também passa a se
  executar por fase, cada uma num arquivo vivo: ele tem 99 KB, e o próprio kit pede cerca de 10 KB
  (`pecas/spec/templates/operacao-barata.md:62`).
- **A economia do prumo passa a valer no próprio kit** ([análise de 04/12/2026](041226-2-economia-no-proprio-kit.md)):
  hoje a delegação daqui não economiza, porque não há degrau barato.
- **O contraditório na medida do risco** (seção 9): uma escada de cinco níveis, do validador ao cético
  na especificação. O review passa a conferir os critérios de aceite, e cada tarefa passa a ter `prova:`.

## 1. O ponto comum dos frameworks estudados

| O que todos fazem | Spec Kit | BMAD | cc-sdd | O prumo hoje |
|---|---|---|---|---|
| Portão antes do código | `/speckit.analyze` depois das tarefas; o CRITICAL pede resolver antes do implement | Prontidão para implementar (PASS, CONCERNS ou FAIL) | Aprovação por fase; GO ou NO-GO no desenho | Só a autorrevisão do autor |
| Quem valida não é quem escreveu | Comando separado | Chat novo por fase; revisor sem contexto | Comando separado | O `review` existe, mas depois do código |
| Só lê, com gravidade e veredito | CRITICAL a LOW | PASS, CONCERNS, FAIL e WAIVED | GO, NO-GO e verificação manual | A triagem do `review`: rebater quando o revisor erra (`SKILL.md:147`) |
| Requisito ligado à tarefa | Cobertura | História com contexto | ID do requisito na tarefa | "AC sem tarefa" no validador |
| Caminho curto para tarefa pequena | — | Quick Flow | Validação opcional | A tabela de `roteamento.md` |
| Contexto mínimo por agente | — | Documento quebrado em pedaços e contexto da história | Steering | Leitura proporcional e `contexto` mínimo |
| O humano decide o que é dele | — | WAIVED com motivo; decisão necessária | Aprovação | Perguntar antes de executar |

O prumo tem algo que nenhum dos três tem: o medidor, que já separa o custo por tipo de agente
(`pecas/claude/medir-consumo.py:344-351`).

## 2. O melhor de cada um que cabe aqui

| De onde | O quê | Custo em token | Como entra |
|---|---|---|---|
| Spec Kit | Gravidade presa à regra escrita | Nenhum | Violar o `regras.md` é BLOQUEIA por definição |
| Spec Kit | O checklist como teste do próprio texto | Nenhum, como script | O validador passa a cobrar o formato Dado, Quando e Então do AC, como o `feature.md` já pede. Passa também a pegar "adicionar validação" e "tratar erros": a regra (`SKILL.md:98`) as proíbe, e a regex (`verificar-plano.sh:66-73`) não as tem |
| BMAD | Lentes independentes e triagem que dispensa achado sem prova, com o motivo | Só quando há desenho novo | Lentes no juiz; triagem obrigatória pelo autor |
| BMAD | WAIVED: o dono aceita o risco, com o motivo | Nenhum | Um desfecho a mais na triagem |
| BMAD | Documento quebrado em pedaços | Economiza | O plano de 83 KB se executa por fase (plano do kit, depois do resumo) |
| cc-sdd | Veredito explícito, inclusive "precisa de gente" | Nenhum | Segue, segue com correções, não segue, decisão do dono |
| cc-sdd | Foco no que é crítico | Economiza | Teto só para NOTA: até 5. BLOQUEIA e CORRIGE não têm teto, porque o juiz 2 achou 6 bloqueios reais |
| Pesquisa | O juiz não recebe o raciocínio do autor; julga por critério; é avisado dos vieses; refaz a prova antes de devolver | Nenhum | No contrato da peça |

**O que não cabe:**
- **A cota mínima de achados da versão antiga do BMAD.** Gasta token achando defeito que não existe.
- **Um documento de prontidão à parte.** O rastro mora no plano.
- **Um painel de juízes iguais.** Nenhum juiz deste plano repetiu lente; a escolha é por cobertura.
- **Juiz em toda tarefa.**

## 3. Onde este parecer contradiz o pedido, e a si mesmo

1. **Não há um juiz no PLAN e outro no TASKS, e sim um portão só.** Dois juízes leem duas vezes a mesma
   spec e o mesmo código. O portão fica antes de apresentar a quebra ao humano.
   - Na tarefa de 4 fases com desenho novo, ele julga o desenho e o grafo numa leitura. O custo: um erro
     de desenho refaz o TASKS. Para diminuí-lo, o juiz começa pelo desenho e para ali se achar BLOQUEIA.
   - Quando a tarefa muda a direção do produto, o desenho se julga antes do TASKS, como foi com o plano
     do kit.
2. **O juiz não é a fonte principal de qualidade barata.** A ordem de custo é: script, pergunta ao
   humano, um juiz, vários juízes. Por isso, o que um juiz acha duas vezes vira regra do validador.
3. **O peso sai do que resta decidir, não do tamanho** (`roteamento.md:45`). A versão anterior deste
   parecer punha um juiz em toda tarefa de 4 fases, que dispara por "mais de 3 arquivos". O kit já
   registrou o resultado de um juiz relendo a `spec/` toda vez: em dois projetos, o review saiu mais
   caro que a tarefa revisada (`roteamento.md:129-131`).

## 4. O portão

> Revisto na seção 9, em 04/12/2026: o nível do contraditório sai do risco, pela escada
> de lá.

| Tarefa, pela tabela | Validação |
|---|---|
| SPECIFY e IMPLEMENT, ou com TASKS de 1 a 3 arquivos | O validador |
| 4 fases sem desenho novo: padrão conhecido, decisão já paga | O validador e a autorrevisão de hoje |
| 4 fases com desenho novo | Um juiz, antes de apresentar a quebra. Tocar o `regras.md` soma a lente de segurança ao mesmo juiz, e não um juiz a mais |
| Tudo: muda a direção ou invalida a `spec/` | O desenho julgado antes do TASKS, por duas ou três lentes em paralelo, e um juiz cruzado nas correções |

- **"Desenho novo"** é componente, contrato ou modelo de dado que o projeto ainda não tem. A sessão diz
  em uma linha se há, como já faz com a profundidade (`SKILL.md:33`), e o usuário corrige.
- **As lentes:** desenho e situações; regressão, inclusive do código de hoje (o único bloqueio do juiz
  4 foi um defeito da v1.4.0); completude, que pode ir ao `levantamento`, no degrau leve; execução,
  que confere se cada tarefa roda com o executor e o `contexto` dela; e segurança.
- **O lembrete.** Com o opcional ligado, o `aviso-plano`, que é peça, acrescenta uma linha para o modelo
  quando o grafo fica verde numa feature com `## Notas técnicas` preenchida, que é o sinal de que houve
  PLAN. Ele não tem como saber se houve desenho novo, e por isso só lembra; não barra.
- **A medida.** O juiz começa como opcional (`decide: usuario`). As primeiras rodadas se medem, e a
  "Calibração" de `roteamento.md` decide se ele passa a entrar sem pergunta. Até lá, a instalação o mostra como
  recomendado (seção 6).

## 5. A peça `juiz`

- **É peça, sem lacuna.** Os quatro agentes de hoje são instâncias (`maquina.json:376` em diante),
  copiadas uma vez e nunca atualizadas. Como instância, o juiz nunca chegaria ao projeto que já existe.
  Como peça com o modelo preenchido pelo projeto, ficaria `editada` e seguraria a versão.
  - No Claude, `model: inherit`. O kit proíbe trocar modelo e esforço na chamada (`roteamento.md:84`),
    e a chave de modelo por agente só chega na F5.
  - No OpenCode, sem a linha `model:` e com `permission.task: deny`. Lá o plugin não sabe quem chama, e
    quem segura a delegação é a permissão do agente (`trava-pleno.py:15`).
  - O custo se controla pela frequência e pelo escopo, não rebaixando o juiz.
- **O frontmatter:**
  - `effort: high` e `maxTurns: 30`, ou `steps` no OpenCode, porque sem eles o juiz herda o `xhigh` do
    PLAN (`roteamento.md:82-84` e `:119`);
  - ferramentas de leitura e busca, mais o `Bash` só para experimento numa pasta temporária;
  - a `description` sem "use proactively".
- **O `trava-pleno`** ganha `"juiz": ()` no `DESCE` (`pecas/claude/hooks/trava-pleno.py:29`), com um
  caso no harness: o juiz não chama ninguém.
- **A entrada:** os caminhos do plano, da feature e do código citado, e a lente. Sem o raciocínio, a
  conversa e a autoavaliação do autor.
- **O escopo:** o juiz lê o que o plano cita e o que precisar para provar um achado. Não varre o
  repositório.
- **A saída:**
  - os achados, cada um com peso (BLOQUEIA, CORRIGE ou NOTA), prova e correção mínima;
  - no máximo 5 NOTAs;
  - as linhas "conferido: X";
  - o que ficou fora do escopo;
  - o veredito.
- **Contra a bajulação:**
  - sem elogio e sem cota;
  - achado sem prova se dispensa;
  - aviso de autopreferência, de prolixidade e de afirmação segura;
  - a prova se refaz antes de devolver.
- **O limite honesto.** O `Bash` escreve (`trava-escrita.py:9-12`). "Nunca edita" é contrato, e a guarda
  é a triagem do autor.
- **A triagem** é do autor e obrigatória. Cada achado sai como aceito (com onde ficou), recusado (com a
  prova), risco aceito pelo dono ou decisão do dono.
- **A conferência no plano é curta, para caber nos ~10 KB.** Leva:
  - as contagens;
  - a tabela de BLOQUEIA e CORRIGE;
  - as NOTAs só contadas;
  - a linha "não julgado".

  O formato é fixo, para o medidor contar os achados aceitos.

## 6. Código e nomes na versão do juiz

A convenção mora no plano do kit (seção 2, "O código do prumo"). A versão do juiz vem antes da F1. Ela
segue a convenção no que toca e não renomeia nada, porque a troca de nomes é a primeira tarefa da F1.

- **Uma fonte, dois runtimes.**
  - O juiz nasce em `manutencao/agentes/juiz.md`, com o frontmatter de cada runtime em
    `manutencao/agentes/frontmatter/`.
  - O `gerar-agentes.py` grava as duas cópias em `pecas/`, e o `tests/agentes.test.py` confere que a
    cópia bate com a fonte. A conta dele passa de 7 para 9 cópias (`tests/agentes.test.py:36`).
  - Nada se escreve à mão em `pecas/claude/agents/` nem em `pecas/opencode/agents/`.
- **Cada fato num lugar:**
  - o contrato do juiz, na peça;
  - o disparo, numa frase da skill `spec`, que vale só com o juiz instalado;
  - o lembrete, no `aviso-plano`, também só com o juiz instalado;
  - as frases proibidas, na lista que já existe no validador (`verificar-plano.sh:66-73`).

  O `roteamento.md` não ganha linha, porque é instância e não chega ao projeto que já existe.
- **No manifesto, o juiz é peça com o opcional `juiz`, que entra só com sim.**
  - Na forma dos outros opcionais, ele entraria em todo projeto sem perguntar (juiz 8). A peça de
    opcional só fica fora com `false` gravado (`copias.py:50-56`, `atualizar.py:492-498`), e o padrão
    não se grava (`respostas.py:40`).
  - Por isso o "entra só com sim" da F1 (item 4) vem para esta versão: o campo e as quatro regras. A
    migração das instâncias fica na F1.
  - **Para quem instala, o juiz aparece como recomendado** (pedido do dono, 04/12/2026):
    - na instalação, a pergunta de módulos (`respostas.py:383-391`) o mostra com o rótulo
      "recomendado" e já marcado. O caminho do Enter e o `--recomendado` o ligam (`perguntas.py:283`),
      e o sim fica gravado como resposta;
    - no projeto que já existe, o `atualizar` não o instala sozinho. O "decida o opcional"
      (`pendencias.py:171-174`) o mostra como recomendado, com o comando `--opcional juiz=sim`;
    - no manifesto, `padrao: true` dá o rótulo e o Enter, e o campo do "entra só com sim" garante que
      ele nunca entre sem resposta.
- **Os nomes.**
  - `juiz` é substantivo de papel, como `navegador` e `mecanico`, e vai sem prefixo.
  - O teste novo leva o nome do arquivo que testa.
  - Cada frase nova do validador ganha um fixture que passa e outro que reprova, no padrão dos de hoje.
- **No `trava-pleno.py`,** entra `"juiz": ()` no `DESCE`, com o caso no harness. A docstring passa a
  dizer o que ele faz: quem pode chamar quem. O nome do arquivo fica, porque renomear arquivo instalado
  é migração.
- **Mutantes declarados:** um teste falha quando se tira a chave do `DESCE`, a frase da skill, a linha
  do aviso, uma frase do validador ou a condição do "entra só com sim". Nesta versão eles rodam à mão
  e ficam anotados no plano da versão, porque o executor nasce na F1.

## 7. Decisões do dono

**Aprovadas em 04/12/2026, todas pela recomendação:**
1. **O portão com juiz, como peça,** só quando há desenho novo.
2. **Opcional, recomendado e medido.** A pessoa decide, e a instalação o mostra como recomendado e já
   marcado (dono, 04/12/2026). Só os números da "Calibração" fazem ele entrar sem pergunta.
3. **A economia do prumo vale também no próprio kit.** O dono reviu, em 04/12/2026, a recomendação de
   deixar o kit só no formato. A análise e a proposta estão na
   [análise de 04/12/2026](041226-2-economia-no-proprio-kit.md).
4. **A seção 6 antiga foi para o plano do kit,** na seção 2 ("O código do prumo"), com o desmonte fase
   a fase e os nomes que o dono pediu.
5. **A ordem:** a F0 (1.4.1), depois a versão do juiz (1.5.0), depois a F1.

**Delegadas, pela recomendação:**
- `model: inherit`, `effort: high` e `maxTurns: 30` no juiz;
- o teto de NOTA e o formato curto da conferência;
- as duas regras novas no validador, cada uma com fixture;
- o catálogo como peça e os mutantes fora do padrão de teste;
- a F0 sem módulo novo;
- os nomes instalados ficam como estão (plano do kit, seção 2).

## 8. Conferência

Um juiz, o juiz 7, que custou 312 mil tokens no total da rodada. Achou 2 BLOQUEIA, 13 CORRIGE e 15 NOTA.
Todos foram aceitos, menos uma parte da N15.

| Achado | Peso | Onde ficou |
|---|---|---|
| O juiz como instância, ou com modelo por chave, não cabe no kit antes da F5 | BLOQUEIA | Seção 5: peça sem lacuna |
| "O teste importa a regra" desarma a mutação | BLOQUEIA | Plano do kit, seção 2, regra 2 |
| O grafo não pode morar no plano datado | CORRIGE | Plano do kit: como cada fase se executa |
| O kit executar o próprio grafo tem pré-condições | CORRIGE | Decisão 3 |
| O `acoes` não faz backup e para na primeira falha | CORRIGE | Plano do kit, seção 2, regra 3 |
| As predefinições não estão no manifesto | CORRIGE | Plano do kit, seção 2, regra 5 |
| O padrão não chegava ao projeto | CORRIGE | Plano do kit, seção 2, regra 5, e a F1 do plano do kit |
| A F0 movia código | CORRIGE | Plano do kit: a F0 sem módulo novo |
| Um juiz em toda tarefa de 4 fases não se paga | CORRIGE | Seções 3 e 4 |
| Faltavam esforço e teto de turnos | CORRIGE | Seção 5 |
| O aviso não sabe a profundidade | CORRIGE | Seção 4: só lembra |
| Os portões humanos ficaram de fora | CORRIGE | Resumo; seção 3 |
| A lição 1 errava no juiz 4 | CORRIGE | Seção 4: a lente de regressão |
| Faltavam decisões | CORRIGE | Seção 7 |
| Os mutantes não diziam onde rodam | CORRIGE | Plano do kit, seção 2, regra 8 |

**Recusado em parte.** O juiz conhece outros nomes para as lentes do BMAD. Os da seção 2 vêm da página
lida em 04/12/2026. O resto da N15 foi aceito: o CRITICAL "pede resolver"; o cc-sdd vem de wiki gerado por
IA; e há fontes para a prolixidade e a autopreferência.

**O juiz 8** julgou as seções 6 e 7 e a parte de código do plano do kit (seção 15 de lá). Três dos
achados dele ficaram aqui:

| Achado | Peso | Onde ficou |
|---|---|---|
| Na forma dos outros opcionais, o juiz entraria em todo projeto, sem perguntar | BLOQUEIA | Seção 6: o "entra só com sim" vem para esta versão |
| O executor de mutantes só nasce na F1 | CORRIGE | Seção 6: mutantes à mão, anotados |
| No OpenCode, o juiz precisa de `permission.task: deny`, e o teste dos agentes conta 9 cópias | NOTA | Seções 5 e 6 |

**Não julgado:** o ponto comum, o melhor de cada um e as contradições (seções 1 a 3), e as revisões
feitas a partir dos juízes 7 e 8.

## 9. Acréscimo: o contraditório na medida do risco

> 04/12/2026. Vem da prática de qualidade do BMAD que o dono trouxe: o teste desenhado pelo risco antes
> do código (TEA), a revisão que conhece o plano e as sessões adversárias (PRFAQ). O dono concordou com
> os dois pontos em que este parecer discorda dela: tamanho não é gatilho, e cético sem prova só faz
> barulho. O resto ele aprovou no mesmo dia. Não julgado: o juiz da 1.5.0 confere isto no TASKS
> dela.

**O que o prumo já tem.** O juiz desta versão já é o cético: não tem cota de achados, só aceita achado
com prova, e o autor só rebate com prova. O review já é proporcional: só roda em tarefa de 3 ou 4 fases
(`SKILL.md:136`).

**O que falta (conferido no código):**
1. **Um review que conheça o plano.** Hoje ele revisa o código por categoria (`review.md:78`, o teste),
   mas não confere os critérios de aceite da feature.
   - A sessão passa a entregar a feature ao review, que responde critério por critério: atendido com
     teste, atendido sem teste ou não atendido.
   - A instrução vai na skill `spec`, que é peça. O `review.md` é instância e não chegaria a projeto que
     já existe.
2. **A prova de cada tarefa, no grafo.** Hoje o validador só cobra o `decidir:`.
   - Cada tarefa ganha o campo `prova:`: o teste que falha antes e passa depois, ou "mecânica: a suíte".
   - O `verificar-plano.sh` cobra o campo, com um fixture que passa e outro que reprova.
   - O juiz confere se a prova cobre o risco, só do nível 2 em diante.
3. **O cético na especificação**, só no nível 4. É uma lente que pergunta "isso deveria existir? o
   problema é mesmo este?", antes de qualquer desenho. Ele também prova, com um fato do código, um dado
   medido, um custo ou a palavra do próprio usuário. Sem fato, a dúvida vai para as perguntas da
   feature e não conta como achado.
4. **A réplica.** Quando o autor contesta um achado BLOQUEIA, o achado volta ao juiz uma vez, só ele e
   com a contraprova. Se continuarem discordando, decide o dono.

**A escada.**
- A profundidade (as fases) continua saindo da tabela do `roteamento.md`. O nível do contraditório sai
  do risco (`roteamento.md:45`), por esta escada, que substitui a tabela da seção 4.
- A sessão diz o nível em uma linha, como já diz a profundidade (`SKILL.md:33`), e o usuário corrige.

| Nível | Quando | O que entra | Custo a mais |
|---|---|---|---|
| 0 | Tarefa mecânica ou já decidida | Validador, suíte e a `prova:` de cada tarefa | Quase zero |
| 1 | Padrão conhecido, em várias fases | Mais o review que confere critério por critério | Um review |
| 2 | Desenho novo | Mais um juiz cético antes de apresentar a quebra em tarefas | Um juiz |
| 3 | Mexe em trava ou no `regras.md` | Mais a lente de segurança no mesmo juiz, e mutação | Uma lente |
| 4 | Muda a direção do produto | Mais o cético na especificação, duas ou três lentes em paralelo, um juiz cruzado e a réplica | De três a cinco juízes |

O custo medido aqui foi de 275 a 312 mil tokens por juiz no modelo mais caro, contra 67 mil por tarefa
fechada no Sonnet. O nível 4 inteiro, no modelo mais caro, passa de 1 milhão de tokens.

**O juiz em outro modelo.** Um juiz que roda num modelo diferente do autor tende menos a preferir o
texto do autor, e o modelo médio é mais barato. Para calibrar, na F0:
- o juiz da F0 roda como hoje, e um segundo, no Sonnet, recebe o mesmo escopo, uma única vez;
- os achados dos dois se comparam;
- se o do Sonnet pegar o que importa, a peça passa a ter `model: sonnet`, escrito por extenso e sem
  lacuna. Isso revê o `model: inherit` da seção 7.

**Decisões do dono, aprovadas em 04/12/2026:**
1. **Isto entra na versão do juiz (1.5.0),** porque é o mesmo portão.
2. **A calibração acontece na F0,** com os dois juízes, uma vez. Custa cerca de 70 mil tokens a mais e
   dá o número que decide o modelo do juiz em todo projeto.

### Escada por complexidade (D9, 1.5.0)

> 04/12/2026. Substitui a escada de cinco níveis desta seção (a tabela de "A escada", níveis 0 a 4). É a
> decisão D9 do [041226-4-otimizacao-pela-f0](041226-4-otimizacao-pela-f0.md), direção do dono de
> 04/12/2026: o nível 3 tinha um juiz só. Na calibração da F0, o defeito mais grave, a forma de comando
> que abriria a trava, só o juiz do outro modelo viu.

| Nível | Quando | Juízes |
|---|---|---|
| 0, 1 | mecânica ou padrão conhecido | nenhum |
| 2 | desenho novo | 1, em modelo diferente do autor |
| 3 | trava, segurança, `regras.md` | 2 em paralelo, em modelos diferentes: o adversário, que só vê o diff, e o caçador de regressão, que roda a suíte num clone |
| 4 | direção do produto | 3: mais o cético da especificação, e a réplica |

Sem bajulação: alegação e caminhos, nunca a conclusão; sem cota; achado só com prova; "nada achado"
lista o que conferiu. Base: as lentes do BMAD e a calibração da F0 (10 e 9 de 13 sozinhos, 13 juntos).

## Fontes

- [BMAD: revisão de mudança, lentes e triagem](https://docs.bmad-method.org/build/review-a-change/)
- [BMAD: planejamento por escala](https://www.mintlify.com/bmad-code-org/BMAD-METHOD/concepts/scale-adaptive-planning)
- [BMAD: portão de QA (cópia da comunidade)](https://cdn.jsdelivr.net/npm/@ptnglobal/bmad-method@4.43.1/bmad-core/tasks/qa-gate.md)
- [BMAD: documento quebrado em pedaços](https://app.unpkg.com/bmad-method@4.35.0/files/bmad-core/tasks/shard-doc.md)
- [BMAD: prontidão para implementar](https://tessl.io/registry/skills/github/bmad-code-org/BMAD-METHOD/bmad-check-implementation-readiness)
- Spec Kit: o comando `/speckit.analyze`
- [Spec Kit: checklist (cópia da comunidade)](https://smithery.ai/skills/dceoy/speckit-checklist)
- [cc-sdd: portões de qualidade (wiki gerado)](https://deepwiki.com/gotalab/cc-sdd/3.3-quality-gates-and-validation)
- [cc-sdd: artefatos e rastreabilidade (wiki gerado)](https://deepwiki.com/gotalab/cc-sdd/6.2-specification-artifacts)
- [Kiro: conceitos de spec](https://kiro.dev/docs/specs/concepts)
- [Juiz de IA com MT-Bench: vieses de posição, prolixidade e autopromoção](https://arxiv.org/abs/2306.05685)
- [Avaliadores de IA reconhecem e favorecem o próprio texto](https://arxiv.org/abs/2404.13076)
- [Autopreferência em avaliação por rubrica](https://arxiv.org/abs/2604.06996)
- [Aviso de viés e autocrítica no juiz de IA (EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.2098.pdf)
