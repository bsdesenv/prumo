# Programa: kit pronto para compartilhar

> 19/11/2026 · kit `prumo` · status: pendente em 04/12/2026, só o plano 1 está concluído; os planos 2 e 3 estão pendentes, com a entrega 9 e as entregas 5 e 7 em aberto, e os planos 4 e 5 seguem propostos
> Cinco planos sequenciais que preparam o kit para devs que nunca o viram. Pronto quando: os cinco
> fecharam, cada um com a sua prova.

## 1. Por que

O kit vai ser compartilhado com devs de outros stacks. A análise de 19/11/2026 achou quatro frentes:
travas que liberam o comando quando falham; nomes de outros projetos e acoplamento com eles; uma doc
que não diz, de forma simples, como instalar e como atualizar; e o arquivo de instrução e a spec no
git ainda no formato de antes da padronização do `AGENTS.md`.

Um plano só, com tudo, misturaria efeitos e dificultaria achar a causa de uma regressão. Por isso são
cinco, uma alavanca por vez, como na F1.

## 2. Decisões

1. **Trava barra em qualquer falha.** Falta de `python3`, entrada inválida, script que não roda,
   código de saída inesperado: em todo caso, o comando não passa. Trava desligada é avisada ao
   usuário. Avisos e rodapé continuam calados em falha, porque não são trava.
2. **O kit é totalmente genérico daqui para frente.** Nenhum nome de outro projeto nem dado pessoal
   entra na árvore, e uma trava impede a volta. O histórico não se reescreve: os nomes que estão nele
   são de projeto, não dado pessoal, e o que já saiu não se recolhe.
3. **O kit não depende de nenhum outro projeto.** O kit, o container de desenvolvimento e o módulo de
   vídeo são independentes, nos dois sentidos: em 19/11 o usuário decidiu que o container também deixa
   de clonar o kit e de instalar a skill. Quem quiser se acoplar usa a interface pública do kit (o
   ponto de extensão do `pre-commit`), por escolha própria. O que é da máquina fica na máquina.
4. **A instalação continua calibrada para Laravel + Quasar.** A doc diz isso como informação, sem tom
   de alerta, e não promete outro stack: em 19/11 o usuário decidiu que a doc não diz que o kit
   funciona fora dele, e quem tentar tenta por conta própria. A regra do kit deixa de prometer
   qualquer stack.
5. **Instalar e atualizar são dois passos: clonar e pedir.** O usuário clona o kit na raiz da pasta
   dos projetos e, em qualquer projeto, pede "Instale o ambiente de IA a partir do projeto prumo";
   o resto é do agente, sem passo de máquina (decidido com o usuário em 19/11). O README diz isso no
   topo. Cada assunto tem um dono na doc, e os outros arquivos apontam para ele.
6. **`AGENTS.md` é o arquivo de instrução.** O `CLAUDE.md` traz o import `@AGENTS.md` e, depois dele,
   só o que depende de recurso, nome ou preço do Claude Code.
7. **Runtimes suportados: Claude Code e OpenCode.** Quem usa GPT ou Gemini usa pelo OpenCode. Gemini
   CLI e Codex não são suportados, e a doc explica o que funciona neles.
8. **Versionar a spec é opcional, e a instalação pergunta.** Com mais de um dev no repositório, é
   altamente recomendado. Sozinho, é recomendado para quem trabalha com branches, porque a spec fora
   do git não acompanha a branch. O que vai ao git é o que o projeto precisa: nunca dado de máquina,
   dado pessoal do ambiente, dado que conflita entre devs ou chave.
9. **Mudança que mexe na instrução do agente passa pela avaliação** (`avaliacao/avaliar.py`), como
   manda a regra do kit, com o custo aprovado antes.

## 3. Os planos

| # | Plano | O que entrega | Versão | Começa depois de |
|---|---|---|---|---|
| 1 | [Travas que barram](191126-1-travas-que-barram.md) | Toda falha de trava barra; trava desligada é avisada | v1.4.0 | Aprovação |
| 2 | [Kit genérico e independente](191126-2-kit-generico-e-independente.md) | Trava de genérico, árvore limpa, clonar e pedir sem passo de máquina, `pre-commit.d` e a porta de instalação no CI | v1.5.0 | Plano 1 lançado |
| 3 | [Doc para qualquer dev](191126-3-doc-para-qualquer-dev.md) | README de dois passos no topo (clonar e pedir), e um dono por assunto | Sem versão própria | Plano 2 lançado |
| 4 | [AGENTS.md como arquivo de instrução](191126-4-agents-md.md) | Formato novo na instalação, conversão na atualização, avaliação antes e depois | v1.6.0 | Plano 3 fechado |
| 5 | [Spec no git, a porta de entrada e o segundo dev](191126-5-spec-no-git-e-segundo-dev.md) | Porta decidida por diagnóstico, modo de versionamento, lista do que nunca vai ao git, entrada de quem chega e piloto | v1.7.0 | Plano 4 lançado |

Fechado o plano 3, o kit pode ser compartilhado. O grupo recebe os planos 4 e 5 pela atualização, o
que prova também o mecanismo com gente de fora.

## 4. As três portas

Toda mudança chega a um projeto por uma de três portas. Cada plano diz, para cada entrega que muda o
projeto, como ela passa por cada porta, e prova as que toca.

| Porta | Quem chega por ela | Roteiro | O que é script e o que é do agente |
|---|---|---|---|
| Instalação | Projeto que nunca teve o kit: não há spec | `COMO-REPLICAR` | O agente entrevista e escreve a spec e as instâncias a partir dos templates; o `atualizar.py --aplicar`, no Passo 6, traz as cópias diretas |
| Atualização | Projeto que já tem o kit, nesta máquina | `ATUALIZAR` | O `atualizar.py` traz e converte o que é mecânico; o agente porta as instâncias, sem tocar no que o projeto calibrou |
| Entrada | Pessoa que chega a um projeto que já usa o kit: a spec veio pelo git, ou está só na máquina de um colega | Hoje não existe: quem tem a spec cai no `ATUALIZAR`, e quem não tem cai no `COMO-REPLICAR` e cria uma segunda spec sem saber. O plano 5 dá a essa pessoa um caminho próprio | Plano 5 |

O `atualizar.py` não é a instalação nem a atualização: é a parte mecânica das duas. Quem não tem a
spec nunca passa só por ele.

## 5. Regras que valem para os cinco

- **Instalação e atualização profissionais.** O que é mecânico fica em script com harness; o agente
  fica com o julgamento (entrevista, spec, calibração). Toda rodada é idempotente, faz backup antes de
  mudar, para com mensagem quando falta requisito e termina com um relatório: o que fez, o que ficou
  para o usuário (só o que pede decisão dele: os comandos que escrevem em `.git/` o agente roda, com
  aprovação) e como conferir. A porta se decide por
  diagnóstico, nunca pela palavra que o usuário usou.
- **Um plano por vez.** O seguinte começa quando o anterior foi lançado e provado.
- **Prova.** Harness do mecanismo nos dois sentidos (o caso que deve barrar e o que deve passar),
  `sh testar.sh` e o CI verdes. Quando o plano muda o que chega ao projeto: a porta de instalação numa
  cópia descartável de um projeto Laravel + Quasar sem spec; a porta de atualização num projeto
  existente, pelo `ATUALIZAR`, com o portão do passo 6 verde; e, do plano 5 em diante, a porta de
  entrada.
- **Janela da F1.** Nenhum projeto em medição da F1 recebe atualização antes da medição de
  20/11/2026. Depois dela, combinar com a F1 para que cada janela meça uma alavanca só.
- **Versão.** Cada plano escreve na seção "Não lançado" do CHANGELOG, e o lançamento a transforma na
  seção da versão. Os números supõem que nenhuma outra versão saia entre os planos; se sair, cada
  plano leva a minor seguinte.
- **Peça nova.** Entra no `maquina.json` e na tabela do passo 2 do `ATUALIZAR` no mesmo commit e, se
  for hook, com a fiação no `claude/settings.json`.
- **Execução em ondas.** Trocas em massa vão a um subagente de modelo leve, com o modelo explícito na
  chamada, porque o repositório do kit não tem `.claude/agents/`.
- **Texto.** Sem nome de projeto nem dado pessoal. Do plano 2 em diante, `verificar-generico.sh`
  verde antes de cada commit.

## 6. Relação com as fases do programa revisado

- **F2, entrega 4** (respostas no `kit.json`, em andamento): o plano 5 põe o modo de versionamento na
  mesma pergunta do Passo 4 em que a F2 pôs a de runtimes.
- **F2, entrega 6** (migração dos projetos existentes): segue esperando a medição de 20/11, a mesma
  restrição da seção 5.
- **F4, Equipe:** o plano 5 antecipa o pacote de partida e o modo time da seção 4.6. O resto da F4
  (frentes, cartões, rastreador e a lista do que chegou) segue lá.

## Fontes

- Claude Code e `AGENTS.md`: https://code.claude.com/docs/en/memory e o CHANGELOG
  (https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md), versões 2.1.277 e 2.1.281.
- Gemini CLI: https://geminicli.com/docs/cli/gemini-md/,
  https://github.com/google-gemini/gemini-cli/issues/28227 e https://geminicli.com/docs/cli/skills/.
- opencode: https://opencode.ai/docs/rules/ e https://opencode.ai/docs/skills.
- Codex: https://learn.chatgpt.com/docs/agent-configuration/agents-md.
- Agent Skills: https://agentskills.io/specification.
