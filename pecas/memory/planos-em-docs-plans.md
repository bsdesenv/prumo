---
name: planos-em-docs-plans
description: "Planos de implementação devem ser salvos em docs/plans/<data>-<nome>.md do repo, nunca só no diretório do perfil"
metadata: 
  node_type: memory
  type: feedback
---

Todo plano, parecer e análise é gravado em `docs/plans/<data>-<nome>.md` do repositório, com o formato de data que `spec/convencoes-processo.md` fixa (`DDMMAA` por padrão). Em plan mode, o arquivo tem de existir **antes** de pedir aprovação, porque o pedido de aprovação é a pergunta "posso executar?".

**Why:** o usuário consulta os planos de dentro do repositório. Plano que fica só no diretório do perfil (`~/.claude/plans/`) é invisível para ele, e ele já reclamou disso.

**How to apply:** vale para plano, parecer e análise, não só para implementação. Só pular quando ele avisar explicitamente.

Não confundir com `spec/features/<nome>.md`, que é o outro artefato: o plano é histórico datado e imutável, a feature é estado vivo com US/AC/ASM/Q. Tarefa de 3 ou 4 fases gera os dois, com link cruzado. O critério mora na seção "Onde grava" de `spec/convencoes-processo.md`, que é a dona. Sem essa separação explícita o `docs/plans/` vence, porque está no arquivo de instrução que carrega em todo turno, e a `spec/features/` fica vazia para sempre. Ver [[spec-e-a-fonte-de-verdade]].
