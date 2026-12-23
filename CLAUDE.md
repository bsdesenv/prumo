# Trabalho no próprio kit

Uma vez por máquina, rode `python3 manutencao/ligar-no-kit.py`. Ele monta um `.claude/` local, fora do
git, que chama as fontes de `pecas/` (executores, avisos e travas). Para conferir: `--conferir`.

As regras de operação valem pelas fontes, que não se copiam aqui:
`pecas/spec/templates/operacao-barata.md` e `pecas/spec/templates/roteamento.md`.

- Tarefa fechada vai ao executor do degrau, com o contexto mínimo: `mecanico` ou `levantamento` no
  barato, `pleno` no médio. O que um executor pode ler e editar, a sessão principal não lê nem edita.
- Juízes: o painel é o que `verificar-plano.sh` imprime, e o procedimento está em `pecas/spec/templates/juiz.md`; plano que esperou na fila, 1 juiz de direção antes da aprovação. Achado sem prova não conta: é dispensado, com o motivo.
- A fase aprovada roda até o fim sem `/clear`: a sessão conduz e manda cada etapa à peça `etapa`, num contexto
  novo; a regra e as paradas estão na seção "Conduzir a fase" de `pecas/spec/SKILL.md`. Com a sessão pesada, a
  condução vai a um subagente condutor. Nunca ler o plano inteiro: só o arquivo vivo da fase.
- Quando o dev diz a frente ("sou a frente 2"), a sessão roda `sh pecas/scripts/frentes.sh assumir <frente>`: ele grava o
  nome no plano, envia, troca para o branch `frente/<frente>`, grava o registro e entrega o prompt da frente. Recusado, a
  sessão para e diz o motivo ao dev. O `assumir` é da sessão do dev: subagente não o roda. Depois, a sessão executa só o
  prompt entregue.
- Saída de Bash curta; chamadas independentes na mesma resposta.
- No fim de cada fase, meça com `python3 pecas/claude/medir-consumo.py`.
- O portão de entrega neste repositório é `sh testar.sh`; o `verificar-entrega.sh` de `pecas/` é o modelo dos projetos. O `verifica` com mais de um teste usa `sh testar.sh <testes>`.
