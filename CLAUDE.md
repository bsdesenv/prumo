# Trabalho no próprio kit

Uma vez por máquina, rode `python3 manutencao/ligar-no-kit.py`. Ele monta um `.claude/` local, fora do
git, que chama as fontes de `pecas/` (executores, avisos e travas). Para conferir: `--conferir`.

As regras de operação valem pelas fontes, que não se copiam aqui:
`pecas/spec/templates/operacao-barata.md` e `pecas/spec/templates/roteamento.md`.

- Tarefa fechada vai ao executor do degrau, com o contexto mínimo: `mecanico` ou `levantamento` no
  barato, `pleno` no médio. O que um executor pode ler e editar, a sessão principal não lê nem edita.
- Juiz só para desenho novo ou trava, com escopo e teto de turnos. Achado sem prova (arquivo:linha,
  comando e saída, ou número medido) não conta: é dispensado, com o motivo.
- Cada fase numa sessão nova, lendo só o arquivo vivo dela, não os planos inteiros.
- Saída de Bash curta; chamadas independentes na mesma resposta.
- No fim de cada fase, meça com `python3 pecas/claude/medir-consumo.py`.
