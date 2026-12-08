> id 051226-2-frentes-sem-brecha · plano [051226-2-frentes-sem-brecha.md](../051226-2-frentes-sem-brecha.md) · tarefas T-900, T-901, T-907, T-915, T-920, T-921, T-925, T-922, T-923, T-927, T-902, T-924, T-903, T-904, T-908, T-910, T-917, T-909, T-911, T-912, T-926, T-905, T-913, T-916, T-919, T-906, T-914, T-918, T-928, T-929 · gerado por `pecas/scripts/frentes.sh prompts 051226-2-frentes-sem-brecha`: não edite

# Frentes do plano 051226-2-frentes-sem-brecha

## As frentes

| frente | id | quem pegou | tarefas | prompt | guia |
| --- | --- | --- | --- | --- | --- |
| 0 | 051226-2-frentes-sem-brecha.0 | - | T-900, T-901, T-907, T-925, T-927, T-902, T-903, T-904, T-908, T-910, T-911, T-926, T-905, T-906 | - | - |
| 1 | 051226-2-frentes-sem-brecha.1 | - | T-915, T-917, T-909, T-912, T-913, T-916, T-919, T-914, T-918 | [prompt](frente-1/prompt.md) | [guia](frente-1/guia.md) |
| 2 | 051226-2-frentes-sem-brecha.2 | - | T-920, T-921, T-922, T-923, T-924, T-928, T-929 | [prompt](frente-2/prompt.md) | [guia](frente-2/guia.md) |

## O grafo

```mermaid
flowchart TD
  subgraph F0["Fundação"]
    T_900["T-900 · Os contratos: o formato, a interface do frentes.sh, o registro, os comunicados e as regras estreitas"]
    T_901["T-901 · A prova de profundidade: sessão, condutor, etapa, executor, nos dois runtimes"]
    T_907["T-907 · O validador aceita um dev em várias frentes e entrega os dados do plano"]
    T_925["T-925 · A trava de genérico tira do vizinho o worktree do próprio repositório"]
    T_927["T-927 · O kit aposenta o arquivo que já entregou, e a atualização o apaga se está como o kit o entregou"]
    T_902["T-902 · O registro, as cascas fixas e o condutor"]
    T_903["T-903 · A casca do commit: o frente-commit, o frente-trailer e a chamada nos hooks"]
    T_904["T-904 · O registro da frente e o gerador de prompts"]
    T_908["T-908 · O --help e o argumento desconhecido não gravam nos três scripts de manutenção"]
    T_910["T-910 · O validador confere os planos abertos juntos: obra, id único, dono por arquivo e o depois"]
    T_911["T-911 · O validador confere o formato dos comunicados"]
    T_926["T-926 · O README da pasta do plano, gerado junto dos prompts"]
    T_905["T-905 · O assumir: o nome no plano, o push, o branch, o registro e o prompt"]
    T_906["T-906 · Os prompts deste plano e a regra no contexto do kit"]
  end
  subgraph F1["Frente 1"]
    T_915["T-915 · A trava-escrita vê o interpretador com código na linha, a saída dele e o bash -c"]
    T_917["T-917 · O plugin do OpenCode chama a trava-frente"]
    T_909["T-909 · O miolo do rodapé: o frentes.sh trailer grava Plano e Frente no commit"]
    T_912["T-912 · O frentes.sh comunica, lê os comunicados e acha o dono"]
    T_913["T-913 · O frentes.sh diz o resultado do CI do último commit da frente"]
    T_916["T-916 · A trava-frente barra a escrita em arquivo de outra frente e a gravação da frente por subagente"]
    T_919["T-919 · O frentes.sh confere o índice do commit e a faixa não enviada contra a frente da sessão"]
    T_914["T-914 · O frentes.sh diz se a versão pode sair"]
    T_918["T-918 · O teste de cenário e a instalação: dois worktrees, dois planos abertos e o miolo no projeto"]
  end
  subgraph F2["Frente 2"]
    T_920["T-920 · A etapa devolve OUTRA FRENTE, grava pelo comunicar, lê o que chegou e confere o CI"]
    T_921["T-921 · A skill: o arquivo vivo, o registro da frente, os comunicados endereçados, os ids e o depois"]
    T_922["T-922 · A skill: o condutor no lugar da etapa, o CI e o pode sair em #quot;Conduzir a fase#quot;"]
    T_923["T-923 · O roteamento para N frentes e o convencoes com o título pendente e a linha ci"]
    T_924["T-924 · A documentação, o README e o CHANGELOG"]
    T_928["T-928 · O erro de montagem vira regra: a seção na skill e no roteamento e a linha MONTAGEM: nas peças dos executores"]
    T_929["T-929 · O catálogo de erros de montagem e o teste que prende a regra, as peças e a conferência"]
  end
  T_900 --> T_901
  T_900 --> T_907
  T_900 --> T_915
  T_900 --> T_920
  T_900 --> T_921
  T_900 --> T_925
  T_921 --> T_922
  T_901 --> T_922
  T_900 --> T_923
  T_901 --> T_923
  T_907 --> T_927
  T_900 --> T_902
  T_901 --> T_902
  T_927 --> T_902
  T_922 --> T_924
  T_923 --> T_924
  T_902 --> T_903
  T_902 --> T_904
  T_907 --> T_904
  T_902 --> T_908
  T_901 --> T_910
  T_902 --> T_910
  T_907 --> T_910
  T_902 --> T_917
  T_903 --> T_909
  T_904 --> T_909
  T_907 --> T_909
  T_910 --> T_911
  T_904 --> T_912
  T_910 --> T_912
  T_904 --> T_926
  T_904 --> T_905
  T_926 --> T_905
  T_912 --> T_913
  T_912 --> T_916
  T_912 --> T_919
  T_903 --> T_906
  T_905 --> T_906
  T_911 --> T_906
  T_925 --> T_906
  T_913 --> T_914
  T_919 --> T_914
  T_926 --> T_914
  T_903 --> T_918
  T_909 --> T_918
  T_911 --> T_918
  T_914 --> T_918
  T_916 --> T_918
  T_919 --> T_918
  T_906 --> T_928
  T_920 --> T_928
  T_921 --> T_928
  T_922 --> T_928
  T_923 --> T_928
  T_928 --> T_929
```

## Qual arquivo é de quem

### `./`

- `ATUALIZAR.md` · frente 2: T-924
- `CHANGELOG.md` · frente 2: T-924
- `CLAUDE.md` · frente 0: T-906
- `PROBLEMAS.md` · frente 0: T-927
- `README.md` · frente 2: T-924
- `atualizar.py` · frente 0: T-927
- `maquina.json` · frente 0: T-927, T-902, T-903

### `.githooks/`

- `.githooks/commit-msg` · frente 0: T-903
- `.githooks/pre-commit` · frente 0: T-903

### `docs/`

- `docs/DOCUMENTACAO.md` · frente 2: T-924

### `docs/plans/051226-2-frentes-sem-brecha/`

- `docs/plans/051226-2-frentes-sem-brecha/README.md` · frente 0: T-906

### `docs/plans/051226-2-frentes-sem-brecha/frente-1/`

- `docs/plans/051226-2-frentes-sem-brecha/frente-1/prompt.md` · frente 0: T-906

### `docs/plans/051226-2-frentes-sem-brecha/frente-2/`

- `docs/plans/051226-2-frentes-sem-brecha/frente-2/prompt.md` · frente 0: T-906

### `instalador/`

- `instalador/modelos.py` · frente 0: T-902
- `instalador/problemas.py` · frente 0: T-927

### `instalador/borda/`

- `instalador/borda/diagnostico.py` · frente 0: T-927
- `instalador/borda/projeto.py` · frente 0: T-927

### `instalador/nucleo/`

- `instalador/nucleo/aposentadas.py` · frente 0: T-927
- `instalador/nucleo/estado.py` · frente 0: T-927

### `instalador/tela/`

- `instalador/tela/relatorio.py` · frente 0: T-927

### `manutencao/`

- `manutencao/gerar-agentes.py` · frente 0: T-908
- `manutencao/gerar-demonstracoes.py` · frente 0: T-908
- `manutencao/ligar-no-kit.py` · frente 0: T-902, T-908
- `manutencao/verificar-generico.sh` · frente 0: T-925

### `manutencao/agentes/`

- `manutencao/agentes/condutor.md` · frente 0: T-902
- `manutencao/agentes/etapa.md` · frente 2: T-920, T-928
- `manutencao/agentes/levantamento.md` · frente 2: T-928
- `manutencao/agentes/mecanico.md` · frente 2: T-928
- `manutencao/agentes/pleno.md` · frente 2: T-928

### `manutencao/agentes/frontmatter/claude/`

- `manutencao/agentes/frontmatter/claude/condutor.yml` · frente 0: T-902

### `manutencao/agentes/frontmatter/opencode/`

- `manutencao/agentes/frontmatter/opencode/condutor.yml` · frente 0: T-902

### `pecas/claude/`

- `pecas/claude/settings.json` · frente 0: T-902

### `pecas/claude/agents/`

- `pecas/claude/agents/condutor.md` · frente 0: T-902
- `pecas/claude/agents/etapa.md` · frente 2: T-920, T-928
- `pecas/claude/agents/levantamento.md` · frente 2: T-928
- `pecas/claude/agents/mecanico.md` · frente 2: T-928
- `pecas/claude/agents/pleno.md` · frente 2: T-928

### `pecas/claude/hooks/`

- `pecas/claude/hooks/trava-escrita.py` · frente 1: T-915
- `pecas/claude/hooks/trava-escrita.test.py` · frente 1: T-915
- `pecas/claude/hooks/trava-frente.py` · frente 0: T-902

### `pecas/claude/hooks/prumo_frente/`

- `pecas/claude/hooks/prumo_frente/__init__.py` · frente 0: T-902
- `pecas/claude/hooks/prumo_frente/lancador.test.py` · frente 0: T-902
- `pecas/claude/hooks/prumo_frente/regra.py` · frente 1: T-916
- `pecas/claude/hooks/prumo_frente/trava-frente.test.py` · frente 1: T-916

### `pecas/hooks/`

- `pecas/hooks/commit-msg` · frente 0: T-903
- `pecas/hooks/frente-commit` · frente 0: T-903
- `pecas/hooks/frente-trailer` · frente 0: T-903
- `pecas/hooks/pre-commit` · frente 0: T-903
- `pecas/hooks/versionamento.test.sh` · frente 0: T-903

### `pecas/opencode/agents/`

- `pecas/opencode/agents/condutor.md` · frente 0: T-902
- `pecas/opencode/agents/etapa.md` · frente 2: T-920, T-928
- `pecas/opencode/agents/mecanico.md` · frente 2: T-928
- `pecas/opencode/agents/pleno.md` · frente 2: T-928

### `pecas/opencode/plugins/`

- `pecas/opencode/plugins/safety-net.js` · frente 1: T-917
- `pecas/opencode/plugins/safety-net.test.mjs` · frente 1: T-917

### `pecas/scripts/`

- `pecas/scripts/frentes.sh` · frente 0: T-902
- `pecas/scripts/verificar-plano.sh` · frente 0: T-907, T-910, T-911
- `pecas/scripts/verificar.test.sh` · frente 0: T-907, T-910, T-911

### `pecas/scripts/fixtures/abertos/`

- `pecas/scripts/fixtures/abertos/` · frente 0: T-910

### `pecas/scripts/fixtures/comunicados/`

- `pecas/scripts/fixtures/comunicados/` · frente 0: T-911

### `pecas/scripts/fixtures/plano/`

- `pecas/scripts/fixtures/plano/passa-dev-em-duas-frentes.md` · frente 0: T-907
- `pecas/scripts/fixtures/plano/reprova-dev-nome-repetido.md` · frente 0: T-907

### `pecas/scripts/frentes/`

- `pecas/scripts/frentes/assumir.sh` · frente 0: T-905
- `pecas/scripts/frentes/assumir.test.sh` · frente 0: T-905
- `pecas/scripts/frentes/ci.sh` · frente 1: T-913
- `pecas/scripts/frentes/comunicados.sh` · frente 1: T-912
- `pecas/scripts/frentes/dono.sh` · frente 1: T-912
- `pecas/scripts/frentes/faixa.sh` · frente 1: T-919
- `pecas/scripts/frentes/frentes.test.sh` · frente 1: T-912, T-913, T-914
- `pecas/scripts/frentes/indice.sh` · frente 1: T-919
- `pecas/scripts/frentes/indice.test.sh` · frente 1: T-919
- `pecas/scripts/frentes/pode-sair.sh` · frente 1: T-914
- `pecas/scripts/frentes/prompts.sh` · frente 0: T-904, T-926
- `pecas/scripts/frentes/prompts.test.sh` · frente 0: T-904, T-926
- `pecas/scripts/frentes/readme.sh` · frente 0: T-926
- `pecas/scripts/frentes/readme.test.sh` · frente 0: T-926
- `pecas/scripts/frentes/registro.sh` · frente 0: T-904
- `pecas/scripts/frentes/registro.test.sh` · frente 0: T-904
- `pecas/scripts/frentes/trailer.sh` · frente 1: T-909
- `pecas/scripts/frentes/trailer.test.sh` · frente 1: T-909
- `pecas/scripts/frentes/uso.sh` · frente 0: T-902

### `pecas/spec/`

- `pecas/spec/SKILL.md` · frente 2: T-921, T-922, T-928

### `pecas/spec/templates/`

- `pecas/spec/templates/convencoes.md` · frente 2: T-923
- `pecas/spec/templates/erros-de-montagem.md` · frente 2: T-929
- `pecas/spec/templates/feature.md` · frente 0: T-900, T-907
- `pecas/spec/templates/roteamento.md` · frente 2: T-923, T-928

### `tests/`

- `tests/agentes.test.py` · frente 0: T-908
- `tests/atualizar.test.py` · frente 0: T-927
- `tests/combinacoes.test.py` · frente 0: T-902
- `tests/etapa.test.py` · frente 2: T-920
- `tests/frentes-cenario.test.sh` · frente 1: T-918
- `tests/gerar-demonstracoes.test.py` · frente 0: T-908
- `tests/instalacao.test.sh` · frente 1: T-918
- `tests/ligar-no-kit.test.py` · frente 0: T-902, T-908
- `tests/manifesto.test.py` · frente 0: T-902
- `tests/modelos.test.py` · frente 0: T-902
- `tests/montagem.test.py` · frente 2: T-929
- `tests/skill-spec.test.py` · frente 2: T-921, T-922
- `tests/verificar-generico.test.sh` · frente 0: T-925

## Commits de uma frente

O rodapé `Frente: <id>` marca cada commit; este é o comando que lista os de uma frente:

- frente 1: `git log --grep '^Frente: 051226-2-frentes-sem-brecha.1$'`
- frente 2: `git log --grep '^Frente: 051226-2-frentes-sem-brecha.2$'`
