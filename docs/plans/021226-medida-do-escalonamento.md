# A medida do escalonamento: retrabalho por executor, escrita pelo Edit e roteamento por tarefa

> 02/12/2026 · `prumo` · status: concluído em 02/12/2026, na v1.1.0 (commit 6dcb810; CHANGELOG.md, v1.1.0)
> Relacionado: [plano 5](011226-5-escalonamento-na-pratica.md), seção 7, de onde vêm M1, M2 e M3, aprovadas pelo dono em 02/12; [plano 4](011226-4-medicao-honesta.md), seção 6.
> Pronto quando: cada mudança tem fixture que falha antes e passa depois; cada régua cai quando é desligada; uma instalação nova e a atualização de um projeto da 1.0.0 trazem o hook novo ligado no `settings.json`; e a bateria e a trava de genérico ficam verdes.

## 1. O que muda

| # | Mudança | Onde |
|---|---|---|
| M1 | O bloco QUALIDADE do medidor ganha a linha `RETRABALHO por executor`. A entrega (`feat` ou `refactor`) da janela que um `fix` dos 14 dias seguintes tocou conta para o executor da tarefa que o commit cita (`T-NNN`), lido no `executor:` do grafo em `spec/features/`. A linha traz também a fração de entregas que citam tarefa, e a linha de base guarda as duas coisas. O commit de tarefa passa a citar o id dela | `pecas/claude/medir-consumo.py`; `pecas/spec/SKILL.md` (a regra do commit) |
| M2 | O hook `trava-escrita` (`PreToolUse` do `Bash`, só dentro de subagente) recusa a escrita em arquivo do projeto pelo `Bash` e manda usar `Edit` ou `Write`. Fora do projeto (scratchpad, `/tmp`), passa | `pecas/claude/hooks/trava-escrita.py`, o teste, o `maquina.json` e o `pecas/claude/settings.json` |
| M3 | Na skill `consumo`, a fatia do `pleno` no gasto deixa de ser, sozinha, sinal de roteamento errado: o parecer lê tarefas e chamadas por tarefa, e uma mudança de degrau só sai de estudo com amostra de prompts | `pecas/spec/consumo/SKILL.md` |
| B | A linha de base gravada sem preço não pede regravação. Ela já não gera erro, porque o custo fica fora da comparação, e a regravação do ciclo normal resolve. Decisão do dono, de 02/12: daqui para frente | skill `consumo`, roteiro `precos-ausente`, docs e CHANGELOG |

## 2. Decisões (delegadas: "faça")

| # | Decisão | Por quê |
|---|---|---|
| D1 | M1 conta pela entrega que voltou, e não pelo `fix` | O `fix` não tem executor; a entrega tem, pela tarefa que cita. A fração por executor sai das entregas dele, com o n ao lado |
| D2 | Tarefa citada que o grafo não tem conta como "fora do grafo"; executores diferentes no mesmo commit, como "misto" | Esconder isso em "sem tarefa" faria a fração de entregas com tarefa mentir |
| D3 | M2 recusa só o que é autoria de conteúdo: `sed -i`, `perl -i`, e redireção ou `tee` em arquivo do projeto quando o texto vem de `cat`, `echo`, `printf` ou heredoc | Na medição (plano 5, P5), a escrita veio por esses caminhos. A saída de programa gravada em arquivo (`npm test > log`) não é edição, e recusá-la custaria turno à toa |
| D4 | M2 não pega o `python3 - <<` que escreve arquivo | O destino fica dentro do código Python, e adivinhar daria falso positivo. Fica registrado como limite |
| D5 | Entrada do hook que não se lê barra (exit 2), como na `trava-pleno`. Comando que o parser não consegue ler passa | A primeira é falha da trava; a segunda é comando legítimo que o parser não entende, e barrar custaria turno sem proteger nada |
| D6 | M2 vale só no Claude Code | No OpenCode o plugin não sabe se quem chama é subagente (a mesma limitação da `trava-pleno`). A tabela dos runtimes diz isso |
| D7 | M3 não manda o parecer ler prompt | A skill proíbe ler transcript. O parecer propõe o estudo com amostra, feito fora dele, como no plano 5 |

## 3. Execução

1. Fixtures vermelhas: `medir-consumo.test.py` (M1) e `trava-escrita.test.py` (M2).
2. Código de M1 e M2; o manifesto e o `settings.json` do prumo.
3. Texto de M3 e de B; a regra do commit na skill `spec`.
4. Docs: `DOCUMENTACAO.md` (os hooks, a seção 13 e a tabela dos runtimes), o template `ambiente-ia.md` e o CHANGELOG.
5. Provas: `sh testar.sh`, a mutação de cada régua nova, a simulação de instalação nova e de atualização da 1.0.0 com o hook ligado e barrando, e a trava de genérico.

## 4. Como foi executado (02/12/2026)

As decisões D1 a D7 valeram como estão. O que muda, além da seção 1:

- **M1.** O `historico` do medidor passou a ler o corpo do commit e devolve as tarefas citadas. A
  regra do retrabalho virou uma função só (`voltas`), que conta o `fix` na linha antiga e a entrega
  na nova. Rodado no projeto B do plano 5, o medidor dá exatamente a contagem manual de lá:
  `mecanico` 8/23, `pleno` 2/2, misto 5/9 e sem tarefa 7/19, com 64% das entregas citando tarefa.
  O plano 5 dizia 48%, mas eram todos os commits, e não só as entregas: corrigido lá.
- **M2.** O hook novo é peça `core`, ligado no `Bash` ao lado do `safety-net`, com `onFailure:
  block`. A atualização liga o hook sozinha no `settings.json` do projeto, pela fiação dos hooks
  devidos que já existia.
- **B.** A recomendação de regravar a base saiu da skill `consumo`, do roteiro `precos-ausente`, da
  `DOCUMENTACAO.md` e do CHANGELOG.

**Provas**

1. Fixtures vistas vermelhas antes do código: 7 no `medir-consumo.test.py` (M1) e as 32 do
   `trava-escrita.test.py`, novo (M2).
2. Mutação: 29 de 29 réguas deixam o harness vermelho quando desligadas. Das 11 novas, 4 são de M1
   (a tarefa no corpo, o misto, o fora do grafo e a linha impressa) e 7 de M2 (o `sed -i`, a
   redireção de autoria, o `tee`, a saída de programa que passa, o fora do projeto que passa, a
   sessão principal que passa e a fiação no `settings.json`).
3. Simulação, 21 de 21: numa instalação nova e na atualização de um projeto da 1.0.0, a
   `trava-escrita` chega, fica ligada no `Bash` com `onFailure: block` e barra o subagente que
   escreve pelo `Bash`.
4. `sh testar.sh`: no clone de rascunho com tudo commitado, 50 harnesses verdes. Na árvore de
   trabalho, sem commit, o `instalacao.test.sh` e o `portas.test.sh` falham: eles montam o prumo a
   partir do HEAD, onde a peça nova ainda não existe. Os dois arquivos novos estão marcados com
   `git add -N`.
