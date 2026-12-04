# Frente B: o atualizar.py em módulos

> 04/12/2026 · kit `prumo` · arquivo vivo · status: aprovado em 04/12/2026, a desenhar pelo dev 2 ·
> frente B · branch `frente/componentes`
> Decisão do dono no [041226-4](041226-4-otimizacao-pela-f0.md), D7 e D10. As regras de código são as
> da seção 2 do [plano do kit](031226-o-kit-dono-do-codigo.md), linhas 270-400.

## O pedido

Dividir o `atualizar.py` (1.389 linhas, 63 funções de topo) e o `tests/atualizar.test.py` (1.231
linhas, 158 checagens `conferir()`) em módulos de uma responsabilidade, sem mudar o comportamento, e
trazer o teste de arquitetura com o teto de 600 linhas e a lista datada que só encolhe. É a parte
estrutural: o planejar e executar fica na F3, e até lá o `atualizar` escreve como hoje
(`031226:296-301`).

## Os limites da frente

- **Pode mexer:**
  - o `atualizar.py`, que fica como entrada fina, com as funções que o `instalador/acoes.py:315`, o
    `instalador/remocao.py:58` e o `instalar.py:129` carregam;
  - os módulos novos em `instalador/<camada>/` (`nucleo`, `borda`, `tela`): a pasta diz a camada, e o
    módulo diz o assunto, em `snake_case`, como substantivo (`031226:326-340`);
  - o `tests/atualizar.test.py`, os testes novos por módulo e o `tests/arquitetura.test.py` novo.
- **Não pode mexer, porque é da frente A até o merge dela:** `manutencao/`, `maquina.json`, `pecas/`,
  `CLAUDE.md`, os módulos que já existem em `instalador/` (só se importa deles), `tests/instalar*`,
  `tests/manifesto.test.py`, `tests/agentes.test.py`, `tests/skill-spec.test.py`,
  `tests/etapa.test.py`, `tests/modelos.test.py`, `tests/ligar-no-kit.test.py` e
  `tests/atualizar-ajustes.test.py`.
- O CHANGELOG e as docs, cada frente escreve no seu merge.
- Precisou de arquivo da segunda lista? Pare e avise o dono: o recorte errou.

## O que já se sabe (levantamento de 04/12/2026)

| Grupo do `atualizar.py` | Funções | Linhas |
|---|---|---|
| Kit e git | blob, modo_git, pacote, _ler_pacote, historico, nome, executavel, alteradas, sujas | 94-154, 248-288 |
| Classificação do projeto | sinais, atribuicao, opencode_2, precos_do_projeto, pecas | 156-247 |
| Settings, hooks e instâncias | ler_settings, entradas, ganchos, confere, hooks_orfaos, instancias_runtime, copiar_instancias, trocar_orfaos, hooks_devidos, ligar_hooks | 290-488 |
| Allows | citados, partes, padrao, cobre, allows_devidos, acertar_allows, desligada | 489-603 |
| Migração de hook e features | de ler_texto a migrar_features (10) | 604-737 |
| Perguntas e terminal | de em_terminal a linha_escolhas, perguntar_peca, decidir, em_tty | 738-802, 879-926, 987-997 |
| Diagnóstico, cópia e backup | diagnosticar, copiar, fazer_backup, citadas | 803-878 |
| Aplicação e apresentação | aplicar, com_lacunas, _conta, problema_de, imprimir_*, frase_de_atualizacao, kit_json_invalido, main | 927-986, 998-1389 |

Ele importa `copias`, `problemas`, `respostas` e `versao` (`:82-85`), e na hora `pendencias` (`:225`),
`terminal` (`:770`, `:898`) e `ui` (`:992`).

O teste, por assunto: sem rótulo, 90 checagens (126-617); manifesto real, busca do kit e pull (618-710);
experimento de atualização (711-875); comando que barra e projeto só OpenCode (876-1017); detecção do
Claude Code (1018-1045); apresentação e requer (1046-1136); escolhas e `hooks_devidos` (1137-1191);
`hooks_orfaos` e `allows_devidos` (1192-1231).

## Como fazer

1. **Desenhar aqui o grafo,** com `devs: 1` e uma verificação por cláusula em cada critério:
   - antes de mover, um teste de caracterização da saída e do código de saída de hoje;
   - um grupo por tarefa;
   - o teste de arquitetura com um mutante por regra (`031226:371`);
   - o plano do kit passa a dizer a nova ordem (a troca de nomes da F1 depois das duas frentes).
2. **Juízes de nível 3 sobre o desenho, em paralelo e em modelos diferentes:** o adversário da trava,
   porque esse código instala os hooks e as negações, e o caçador de regressão, que roda a suíte num
   clone.
3. **Executar:** pelo laço da frente A quando a T-606 estiver na `desenv`; até lá, pela skill de hoje.
   Um commit por tarefa, com o autor conferido (`git var GIT_AUTHOR_IDENT`) e sem marca de IA.
4. **O combinado de dois devs (041226-4, D10):** ao fim de cada etapa, rebase na `origin/desenv`, suíte
   verde, `merge --ff-only` na `desenv` e push. Merge na `main`, tag e publicação são do dono.

## Grafo de execução

A desenhar no passo 1.
