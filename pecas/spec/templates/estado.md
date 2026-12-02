# Estado atual

> Direção do produto, decisões que sobreviveram e lacunas conhecidas.
> Atualizar sempre que uma tarefa mudar direção, fechar uma lacuna ou abrir outra. Isto é o que uma sessão nova precisa saber e que o código não conta.

---

## Direção atual

Branch de trabalho: `<...>`. Branch principal: `<...>`.

| Tema | Situação |
|---|---|
| | |

---

## Lacunas abertas

Uma lacuna é algo que o código não resolve e que precisa de decisão antes de virar tarefa. Registrar com ID para poder ser referenciada.

> **Quando as fechadas passarem de umas dez, mudá-las de arquivo.** Este é o arquivo mais relido da `spec/`, e lacuna já decidida é peso morto em toda leitura: no projeto de origem eram 65 KB lidos 379 vezes, dos quais 55 KB de resposta já dada. Mover o texto **inteiro** para `_arquivo/lacunas-fechadas.md` — sem resumir, que é o que faria a decisão se perder — e deixar aqui uma linha apontando para lá. A checagem 7 do `spec-analyze` varre os dois arquivos.

### Q-001 — <A pergunta, como pergunta>

**Status:** aberta / respondida.

<O que se sabe hoje, com evidência: onde foi investigado, o que foi confirmado, o que ficou de fora.>

**Antes de codar qualquer coisa, responder:** <a decisão que falta.>

---

## Restrições de processo

<O que é intocável por acordo, não por técnica: arquivos de outro setor, política de versionamento, quem faz backup.>

---

## Suposições em aberto

Uma suposição é uma lacuna que foi preenchida com um palpite razoável para não travar o trabalho. Precisa ser confirmada ou invalidada antes da feature ser dada como pronta.

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-001 | | aberta / confirmada / invalidada | |
