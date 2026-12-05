# Frente B: o atualizar.py em módulos

> 04/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 05/12/2026 (aprovado em 04/12/2026); grafo desenhado,
> conferido pelos dois juízes e com o ok do dono em 04/12/2026, e posto no leve primeiro (D10); a
> execução está na seção Execução ·
> frente B · branch `frente/componentes`
> Decisão do dono no [041226-4](041226-4-otimizacao-pela-f0.md), D7 e D10. As regras de código são as
> da seção 2 do [plano do kit](031226-o-kit-dono-do-codigo.md), linhas 270-400.

## O pedido

Dividir o `atualizar.py` (1.389 linhas, 63 funções de topo) e o `tests/atualizar.test.py` (1.251
linhas depois da T-700, 158 checagens `conferir()`) em módulos de uma responsabilidade, sem mudar o comportamento, e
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

O teste, por assunto, nas linhas de depois da T-700: sem rótulo, 90 checagens (126-617); manifesto
real, busca do kit e pull (618-710); experimento de atualização (711-875); comando que barra e projeto
só OpenCode (876-1037); detecção do Claude Code (1038-1065); apresentação e requer (1066-1156);
escolhas e `hooks_devidos` (1157-1211); `hooks_orfaos` e `allows_devidos` (1212-1251).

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

## Decisões do desenho

- **D1. A ordem segue o import, e cinco funções trocam de grupo.** Módulo não importa o
  `atualizar.py`, que carrega com três nomes (`atualizar`, `atualizar_kit` e `atualizar_kit_check`):
  um grupo só sai quando tudo o que ele chama já saiu. No AST de hoje, os grupos da tabela têm três
  ciclos, e todos passam pela chamada dos allows ao `ler_settings` e por uma chamada à `desligada`:
  allows → settings → classificação → allows; allows → settings → diagnóstico → allows; e allows →
  settings → diagnóstico → classificação → allows. Eles se desfazem assim: `desligada` vai com a
  classificação, porque é regra da peça e não do allow, e com ela somem as únicas chamadas do
  diagnóstico e da classificação aos allows (o `diagnosticar` chama `blob`, `desligada`,
  `executavel`, `historico`, `migravel_hook`, `pecas` e `sinais`; a classificação, a `desligada` no
  `precos_do_projeto`, `atualizar.py:222`); `ler_settings` vai com os allows;
  `texto_do_blob` vai com o kit e git, porque lê o histórico e o `remocao` a carrega; `nome` e
  `citadas` vão para o núcleo. A ordem: kit e git, classificação, migração, diagnóstico, perguntas,
  apresentação, allows e settings. Medido: depois da T-710 o `atualizar.py` ainda passa de 600 linhas
  (cerca de 645), e a T-711 o leva a cerca de 460; é ela que tira a entrada dele da lista datada.
- **D2. O kit da carga.** O `acoes` carrega o `atualizar.py` de novo a cada chamada para nenhum
  estado vazar (`instalador/acoes.py:313-316`), e o `tests/instalar-acoes.test.py:375-407`, congelado,
  roda no mesmo processo um kit falso que só tem o `atualizar.py`: os módulos vêm do `instalador/` do
  kit de verdade, mas o `KIT` tem de ser o falso. Então nenhum módulo tira o `KIT` do próprio
  `__file__` nem guarda `KIT`, `GIT` ou pacote como constante de import. O `atualizar.py` calcula o
  `KIT` como hoje e chama `fonte.usar(KIT)`, que põe o `KIT`, recalcula o `GIT`, zera o cache do
  pacote e devolve o `GIT`; a entrada o guarda, porque o `instalar.py:132` lê `modulo.GIT`. Os outros
  módulos importam o módulo `fonte` e leem `fonte.KIT` e `fonte.GIT` na hora da chamada, e essa é a
  única troca no corpo das funções movidas. Limite
  conhecido: duas cargas de kits diferentes, usadas intercaladas no mesmo processo, passam a dividir o
  estado, e vale a última. Ninguém faz isso hoje, e a F3 passa o `KIT` por parâmetro.
- **D3. A caracterização compara com a base, não com texto gravado.** A frente A muda peças,
  manifesto e módulos do `instalador/` enquanto esta anda, e uma saída gravada quebraria a cada rebase
  sem defeito desta frente. O teste guarda o `atualizar.py` de `9c3af29` como dado
  (`tests/atualizar-caracterizacao/base.py`), monta dois kits com o mesmo `instalador/` atual, um com a
  base e outro com a entrada atual, roda os mesmos cenários nos dois e compara saída, erro, código de
  saída e a árvore do projeto, com o conteúdo de cada arquivo; o terminal se faz pelo `pty` da
  biblioteca padrão. Vale a regra 9 do plano do kit: só
  podem diferir o `versao` e o `atualizado_em`, além do que é do ambiente. A máscara é uma lista
  fechada no teste, e nada além dela: o caminho do kit e do projeto de cada lado, o valor do `versao`
  e do `atualizado_em`, e a hora no nome do backup, por expressão regular. Os mutantes não dependem de
  onde o código mora, porque o arquivo do teste não muda depois da T-701: um troca uma letra de uma
  mensagem, achada em qualquer `.py` de uma cópia do kit atual; dois mexem no resultado do lado atual,
  tirando um allow e um hook do `settings.json` escrito. Os três reprovam. A base sai na F3, quando a
  saída muda de propósito.
- **D4. O que fica na entrada.** O `atualizar.py` guarda o docstring de uso, o `KIT`, o `sys.path`, o
  `ORDEM`, o `main`, o `aplicar`, o `com_lacunas` e o `kit_json_invalido`: é o comando, que vai para
  `comandos/` na F3. Ele reexporta, por import, o que outros carregam: `main`, `blob`, `historico`,
  `nome`, `texto_do_blob`, `sujas`, `alteradas` e `GIT` (o `acoes`, o `remocao` e o `instalar`), e
  `migracao_do_hook`, `migrar_features`, `migravel_hook`, `linha_escolhas`, `imprimir_detalhe`,
  `migrar_hook`, `listas_do_hook`, `inserir_devs` e `base_do_hook` (o `tests/atualizar-ajustes.test.py`,
  congelado). Import que fica sem uso sai.
- **D5. A escrita fica na borda até a F3.** `copiar`, `fazer_backup`, `trocar_orfaos`, `ligar_hooks`,
  `acertar_allows`, `migrar_hook` e `migrar_features` seguem escrevendo no projeto como hoje, porque até
  a F3 o atualizar escreve como hoje. Vão para a borda do assunto delas, e a F3 as leva ao `acoes`
  quando a checagem do escritor ligar. Função que mistura decisão e leitura vai inteira para a borda:
  desmontar, não reescrever.
- **D6. Os testes por módulo.** A checagem que chama direto uma função movida (`sinais`, `desligada`,
  `escolhas_na_atualizacao`, `perguntar_sim_nao`, `hooks_devidos`, `hooks_orfaos` e `allows_devidos`,
  24 usos hoje) vai, na tarefa que move a função, para o `tests/<módulo>.test.py` do módulo, com o
  mesmo rótulo, e importa dele; a troca de `perguntar_sim_nao` e de `subprocess.run` passa a ser no
  módulo `escolhas` (`tests/atualizar.test.py:1168-1180`). O `tests/fonte.test.py`, o primeiro, abre
  como o `tests/atualizar.test.py:21-34` (o `AQUI`, a lista de falhas e o `conferir`, sem o `PACOTE`),
  e os outros testes de módulo copiam o cabeçalho dele. O fim a fim do comando fica no
  `tests/atualizar.test.py`.
  O experimento de atualização dele põe por cima de um clone do HEAD só os `.py` do topo do
  `instalador/` (`tests/atualizar.test.py:723-728`): a T-704 o faz pôr também os `.py` das camadas,
  criando as pastas, senão o clone não tem o módulo ainda sem commit (`ModuleNotFoundError` e quatro
  FALHA, medidos pelo caçador de regressão).
  Módulo sem checagem para receber não ganha teste agora, salvo o `fonte`, pelo comportamento novo do
  D2. Cada tarefa acrescenta ao caso "onde mora", no `tests/atualizar.test.py`, os nomes que moveu,
  escritos como texto, com uma checagem por nome e o rótulo `onde mora: <nome>` (68 no fim): cada um
  está em `vars()` do módulo da tabela, a função tem nele o seu
  `__module__`, e o `atualizar.py` não define o nome no topo, nem por `def` nem por atribuição (pelo
  AST), salvo o `KIT` e o `GIT` do D2. O `tests/atualizar-ajustes.test.py` é da frente A e segue pelo
  `atualizar`, pelos nomes reexportados.
- **D7. O teste de arquitetura.** Cinco regras, cada uma com mutante numa cópia da árvore (mutante
  cujo trecho não se acha conta como falha): (1) o `nucleo/` só importa o `nucleo/` e a biblioteca
  padrão; (2) o `nucleo/` não toca o disco nem a tela: não usa `open`, `print` nem `input`, não
  importa `subprocess`, `shutil`, `pathlib`, `tempfile`, `glob`, `io` nem `tarfile`, não usa
  `sys.stdin`, `sys.stdout` nem `sys.stderr`, e do `os` só usa o `os.sep` e, do `os.path`, `join`,
  `normpath`, `relpath`, `isabs`, `expanduser`, `basename`, `dirname`, `split` e `splitext`, com um
  mutante por tipo (`open`, `os.path.isfile`, `import shutil` e `sys.stdout`); as 14 funções que vão
  para o núcleo usam hoje só `os.sep`, `os.path.join`, `normpath`, `relpath`, `isabs`, `expanduser` e
  o `re`; (3) nenhum módulo do `instalador/` nem entrada da raiz passa de 600 linhas, salvo os da lista
  datada; (4) a lista só encolhe: arquivo dela com 600 linhas ou menos reprova, e entrada com data
  depois de 04/12/2026 também; (5) módulo de camada abre com docstring que não cita plano. A lista é uma
  constante do próprio teste e nasce com o `atualizar.py`, o `instalar.py` e o
  `instalador/problemas.py` (o catálogo, que é dado), cada um com caminho, data (dd/mm/aaaa) e motivo. A checagem do escritor e a exceção do backup do remover ligam na F3 e ficam fora.
  As camadas nascem na T-702, cada uma com um `__init__.py` cuja docstring diz a regra dela: o núcleo
  decide sobre dado e não toca o disco nem a tela; a borda lê o projeto e o kit; a tela tem cor,
  símbolo, seletores e perguntas.
- **D8. Os nomes.** A pasta diz a camada, e o módulo diz o assunto, como substantivo em `snake_case`.
  Nenhum repete o nome de módulo que já existe no `instalador/` (`git`, `perguntas`, `copias` e os
  outros) nem o de outra camada, para o `tests/<módulo>.test.py` não colidir, nem o de uma função ou
  de um nome local do código que move: por isso o kit e o git moram em `fonte`, e não em `historico`
  (função que o `atualizar.py` reexporta), `kit` ou `origem` (nomes locais no `atualizar.py`).
- **D9. Os textos fixos.** A T-703 acrescenta ao plano do kit, sem mexer no resto:
  - na F1 da seção 2, logo depois de "a troca de nomes da tabela, menos a dos comandos, num commit só,
    com a prova da regra 9;", o item "ordem nova (04/12/2026,
    [041226-5](041226-5-componentes-do-atualizar.md)): o teste de arquitetura e o `atualizar.py` em
    módulos chegam antes, pela frente B, e a troca de nomes vem depois das frentes A e B;";
  - no item 8 da seção 5, logo depois de "com a prova da regra 9.", a frase "Ordem nova (04/12/2026):
    a troca de nomes vem depois das frentes A e B, e o teste de arquitetura chega antes, com a frente B
    ([041226-5](041226-5-componentes-do-atualizar.md))."

  A T-712 põe no topo do `CHANGELOG.md`, sob `## Não lançado` (que ela abre se não houver), a entrada
  "- **O atualizar em módulos (frente B).** O `atualizar.py` virou entrada fina: o kit e o git, a
  classificação do projeto, a migração, o diagnóstico, as perguntas, o relatório, os allows e o
  settings.json moram em `instalador/nucleo/`, `instalador/borda/` e `instalador/tela/`, com a mesma
  saída e o mesmo código de saída, que o teste de caracterização compara com a versão de antes. Entra o
  `tests/arquitetura.test.py`: o núcleo não toca o disco nem a tela, e nenhum módulo passa de 600
  linhas, salvo os da lista datada, que só encolhe."
- **D10. O leve primeiro.** Pela regra nova do kit (041226-6, a caminho da `desenv`), cada tarefa vai
  ao mecanico quando o modelo leve a faz com tranquilidade e com a mesma qualidade. O pleno fica só
  com o que tem `decidir` no formato da regra, sem citar decisão deste plano, e com até 5 caminhos no
  `escreve`, nenhum diretório. São três: a T-701 e a T-704, por código que o plano não leu (como
  levar o projeto a cada estado e como o modo pacote reconhece um kit), e a T-702, por portabilidade
  (o Python 3.8 não tem o `sys.stdlib_module_names`). O resto do que era escolha ficou fixo aqui: o
  terminal pelo `pty` (D3), o cabeçalho do teste de módulo (D6) e o formato da lista datada (D7). As
  tarefas mecânicas que repetem a T-704 citam o molde por arquivo:linha: o `fonte.py` e o
  `tests/fonte.test.py` dela, da linha 1, e os imports do kit no `atualizar.py:82-85`.

## Onde cada função mora

| Módulo | Nomes | Tarefa |
|---|---|---|
| `instalador/borda/fonte.py` | `KIT`, `GIT`, `_PACOTE`, `usar` (novo, D2), `blob`, `modo_git`, `pacote`, `_ler_pacote`, `historico`, `executavel`, `alteradas`, `sujas`, `texto_do_blob` | T-704 |
| `instalador/nucleo/caminhos.py` | `nome`; `citadas` | T-704; T-707 |
| `instalador/borda/projeto.py` | `OCULTA`, `MEDIDOR`, `sinais`, `atribuicao`, `opencode_2`, `precos_do_projeto`, `pecas` | T-705 |
| `instalador/nucleo/estado.py` | `desligada`; `problema_de` | T-705; T-709 |
| `instalador/nucleo/pre_commit.py` | `HOOK_ORIGEM`, `LISTAS_HOOK`, `listas_do_hook`, `migracao_do_hook` | T-706 |
| `instalador/nucleo/features.py` | `inserir_devs` | T-706 |
| `instalador/borda/migracao.py` | `VALIDADOR`, `ler_texto`, `base_do_hook`, `migravel_hook`, `migrar_hook`, `sem_devs`, `migrar_features` | T-706 |
| `instalador/borda/diagnostico.py` | `diagnosticar`, `copiar`, `fazer_backup` | T-707 |
| `instalador/tela/escolhas.py` | `em_terminal`, `perguntar_sim_nao`, `escolhas_na_atualizacao`, `confirmar_no_fio`, `linha_escolhas`, `perguntar_peca`, `decidir`, `em_tty` | T-708 |
| `instalador/tela/relatorio.py` | `_conta`, `imprimir_detalhe`, `imprimir_resumo_tty`, `imprimir_final_tty`, `frase_de_atualizacao` | T-709 |
| `instalador/nucleo/allows.py` | `citados`, `partes`, `padrao`, `cobre` | T-710 |
| `instalador/borda/settings.py` | `ler_settings`, `allows_devidos`, `acertar_allows`; `hooks_orfaos`, `instancias_runtime`, `copiar_instancias`, `trocar_orfaos`, `hooks_devidos`, `ligar_hooks` | T-710; T-711 |
| `instalador/nucleo/hooks.py` | `entradas`, `ganchos`, `confere` | T-711 |
| `atualizar.py` | `ORDEM`, `aplicar`, `com_lacunas`, `kit_json_invalido`, `main` e os reexportados do D4 | — |

## Critérios de aceite

#### AC-700 — A suíte volta ao verde, e o caso do comando que barra não depende de tag
- Então o caso "comando que barra" do `tests/atualizar.test.py` monta a fiação antiga (a de antes da
  1.4.1, só a execução) do próprio modelo, sem o teste que confere a peça, e nunca da tag anterior
- E o `tests/atualizar.test.py` passa num commit sem tag e num commit com tag

Verificação:
1. `python3 tests/atualizar.test.py` (os sete casos "comando que barra")
2. `python3 tests/atualizar.test.py` num worktree temporário sem tag (`v1.4.1-3-g9c3af29`) e noutro na
   `v1.4.1`: 0 falha nos dois, em 04/12/2026

#### AC-701 — A saída de hoje fica presa antes de mover
- Então o `tests/atualizar-caracterizacao.test.py` roda a base (o `atualizar.py` de `9c3af29`) e o
  atual sobre os mesmos cenários e compara saída, erro, código de saída e a árvore do projeto depois do
  `--aplicar`, com o conteúdo de cada arquivo
- E os cenários cobrem: diagnóstico e `--aplicar`; kit clone e pacote; projeto Claude, só OpenCode e
  os dois; cada sinal que o `sinais` lê; cada estado do `ORDEM`; peça opcional desligada; hook órfão;
  hook do projeto diferente do modelo; allow devido; `settings.json` do usuário com allow, negação e
  hook próprios, que ficam; pre-commit com lista do projeto; feature sem `devs:`; `kit.json` inválido;
  `--aceitar` e `--trocar`; terminal e pipe; saída 0 e 1
- E só diferem os itens da máscara, que é a lista fechada do D3: o caminho de cada lado, o `versao`, o
  `atualizado_em` e a hora no nome do backup
- E os carregadores leem o mesmo nos dois: o `main` com `resultado`, como o `acoes` chama; `blob`,
  `historico`, `nome` e `texto_do_blob`, como o `remocao`; `sujas`, `GIT` e `alteradas`, como o
  `instalar`
- E reprovam o teste: uma cópia do kit atual com uma letra trocada numa mensagem, achada em qualquer
  `.py` dela; o lado atual sem um allow no `settings.json` escrito; e o lado atual sem um hook nele

Verificação:
1. `python3 tests/atualizar-caracterizacao.test.py` (caso base contra atual)
2. `python3 tests/atualizar-caracterizacao.test.py` (um caso por item da lista de cenários)
3. `python3 tests/atualizar-caracterizacao.test.py` (caso da máscara, com a lista fechada)
4. `python3 tests/atualizar-caracterizacao.test.py` (caso dos carregadores)
5. `python3 tests/atualizar-caracterizacao.test.py` (os três mutantes)

#### AC-702 — O teste de arquitetura confere as camadas e o teto
- Então o `nucleo/` só importa o `nucleo/` e a biblioteca padrão
- E o `nucleo/` não usa `open`, `os.path.exists`, `os.listdir`, `subprocess`, `print` nem `input`
- E nenhum módulo do `instalador/` nem entrada da raiz passa de 600 linhas, salvo os da lista datada
- E a lista só encolhe: arquivo dela com 600 linhas ou menos reprova, e entrada com data depois de
  04/12/2026 também
- E cada módulo de camada abre com docstring que não cita plano
- E cada regra tem um mutante, numa cópia da árvore, que reprova; trecho que não se acha conta como
  falha

Verificação:
1. `python3 tests/arquitetura.test.py` (caso do import)
2. `python3 tests/arquitetura.test.py` (caso da E/S)
3. `python3 tests/arquitetura.test.py` (caso do teto)
4. `python3 tests/arquitetura.test.py` (casos da lista: arquivo que encolheu e data nova)
5. `python3 tests/arquitetura.test.py` (caso da docstring)
6. `python3 tests/arquitetura.test.py` (os mutantes, um por regra)

#### AC-703 — O atualizar.py vira entrada fina sem mudar o comportamento
- Então cada nome mora no módulo da tabela "Onde cada função mora"
- E o `atualizar.py` guarda o comando e reexporta os nomes do D4
- E o `atualizar.py` fica com até 600 linhas e sai da lista datada
- E a caracterização passa em toda tarefa, e a saída presa dela não muda depois da T-701: o teste só muda por commit da T-701 (o 8a38229, de 05/12/2026, trocou só o tempdir, para o macOS)
- E a suíte inteira passa

Verificação:
1. `test "$(python3 tests/atualizar.test.py | grep -c '^ok     onde mora: ')" -eq 68` (caso "onde
   mora": `vars()` do módulo, `__module__` da função e o AST do `atualizar.py`, um por nome da tabela)
2. `python3 tests/atualizar-ajustes.test.py && python3 tests/instalar-acoes.test.py && python3 tests/remocao.test.py && python3 tests/remover.test.py`
3. `python3 tests/arquitetura.test.py && test "$(wc -l < atualizar.py)" -le 600` (sem o `atualizar.py` na lista)
4. `python3 tests/atualizar-caracterizacao.test.py && test "$(git log --format=%h -- tests/atualizar-caracterizacao | wc -l)" -eq 1 && test "$(git log --format=%s -- tests/atualizar-caracterizacao.test.py | grep -vc 'T-701')" -eq 0`
5. `sh testar.sh`

#### AC-704 — O KIT, o GIT e o pacote valem por carga
- Então o `atualizar.py` chama `fonte.usar(KIT)` a cada carga, e o `usar` põe o `KIT`, recalcula o
  `GIT` e zera o cache do pacote
- E um kit carregado depois de outro, no mesmo processo, vê o seu `KIT`, o seu `GIT` e o seu pacote, e
  não os do anterior
- E nenhum módulo de camada, fora o `fonte`, lê `KIT` ou `GIT` soltos nem os importa por nome, e
  nenhum usa `__file__`: lê `fonte.KIT` e `fonte.GIT` na hora da chamada
- E o kit falso do `tests/instalar-acoes.test.py`, que só tem o `atualizar.py`, segue passando

Verificação:
1. `python3 tests/fonte.test.py` (caso usar)
2. `python3 tests/fonte.test.py` (caso de um kit de pacote carregado depois de um clone)
3. `python3 tests/fonte.test.py` (caso dos nomes soltos, pelo AST dos módulos de camada, com um
   mutante por forma: nome solto, import por nome e `__file__`)
4. `python3 tests/instalar-acoes.test.py`

#### AC-705 — O teste do atualizar se divide por módulo
- Então a checagem que chama direto uma função movida vai para o `tests/<módulo>.test.py` dela e
  importa do módulo
- E o `tests/atualizar.test.py` fica com o fim a fim do comando e o caso "onde mora"
- E nenhuma checagem se perde: cada um dos 146 rótulos fixos de hoje está no `tests/atualizar.test.py`
  ou num teste por módulo, e as 12 checagens de rótulo montado (f-string) seguem 12 ou mais

Verificação:
1. `python3 tests/projeto.test.py && python3 tests/estado.test.py && python3 tests/escolhas.test.py && python3 tests/settings.test.py`
2. `test "$(grep -cE '\.(sinais|desligada|escolhas_na_atualizacao|perguntar_sim_nao|hooks_devidos|hooks_orfaos|allows_devidos)\b' tests/atualizar.test.py)" -eq 0` (não depende do nome do módulo carregado; hoje dá 24)
3. `python3 -c "import re,subprocess as s;v=s.run(['git','show','c00b05e:tests/atualizar.test.py'],capture_output=True,text=True).stdout;n=''.join(open('tests/%s.test.py'%m).read() for m in ('atualizar','projeto','estado','escolhas','settings'));r=lambda t:set(re.findall(r'conferir\(\"([^\"]+)\"',t));f=lambda t:len(re.findall(r'conferir\(f\"',t));print(sorted(r(v)-r(n)));exit(bool(r(v)-r(n)) or f(n)<f(v))"` (hoje, só com o `tests/atualizar.test.py`: 146 rótulos, 12 montados, nenhum perdido)

#### AC-706 — O plano do kit diz a nova ordem
- Então a F1 da seção 2 do `031226` diz que o teste de arquitetura e o `atualizar.py` em módulos chegam
  antes, pela frente B
- E a F1 da seção 2 e o item 8 da seção 5 dizem que a troca de nomes vem depois das frentes A e B

Verificação:
1. `grep -n "chegam antes, pela frente B" docs/plans/031226-o-kit-dono-do-codigo.md`
2. `python3 -c "import re,sys;t=re.sub(r'\s+',' ',open('docs/plans/031226-o-kit-dono-do-codigo.md').read());sys.exit(not ('regra 9; - ordem nova (04/12/2026, [041226-5]' in t and 'regra 9. Ordem nova (04/12/2026): a troca de nomes vem depois das frentes A e B' in t))"` (cada texto logo depois da sua âncora, que é única: `031226:388` e `:633`)

#### AC-707 — O CHANGELOG diz a frente B
- Então o `CHANGELOG.md` tem a entrada da frente B sob `## Não lançado`
- E nenhuma doc versionada fora de `docs/plans/` cita linha do `atualizar.py` nem uma das 59 funções
  que mudaram de lugar como código, chamada (`nome(`) ou pelo módulo (`atualizar.nome`) (levantado em
  04/12/2026: nenhuma)

Verificação:
1. `grep -n "O atualizar em módulos (frente B)" CHANGELOG.md`
2. `python3 -c "import ast,re,subprocess as s,sys;n='|'.join(x.name for x in ast.parse(open('tests/atualizar-caracterizacao/base.py').read()).body if isinstance(x,ast.FunctionDef) and x.name not in ('main','aplicar','com_lacunas','kit_json_invalido'));p=re.compile(r'atualizar\.py:\d|\b(%s)\(|\batualizar\.(%s)\b'%(n,n));h=[(f,m.group(0)) for f in s.run(['git','ls-files','*.md'],capture_output=True,text=True).stdout.splitlines() if not f.startswith('docs/plans/') for m in p.finditer(open(f,encoding='utf-8').read())];print(h);sys.exit(bool(h))"` (os nomes vêm da base da T-701; hoje, com a mesma lista tirada de `9c3af29`, passa; só pelo nome solto, pegaria `decidir` e `padrao`, que nas docs são palavras do formato)

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 13 tarefas; a T-700, já feita, abre sozinha; caracterização, arquitetura e plano do kit vêm juntos; as oito mudanças escrevem o atualizar.py e vão em fila, na ordem do import (D1)
motivo_serial: a T-700 conserta a suíte, que toda etapa precisa verde

### T-700 — O caso do comando que barra monta o comando antigo no próprio teste [concluida]
- refs: AC-700
- depende: -
- escreve: tests/atualizar.test.py
- possui: -
- le: -
- contexto: tests/atualizar.test.py:732-733, que tirava o projeto antigo da tag anterior, e o bloco do comando que barra
- prova: a fiação derivada do modelo é igual à da v1.4.0 nos 13 hooks e no statusLine; o teste verde sem tag e com tag, em worktree temporário
- verifica: python3 tests/atualizar.test.py
- executor: mecanico

### T-701 — A saída de hoje fica presa num teste [concluida]
- refs: AC-701
- depende: T-700
- motivo_depende: a suíte verde, que a T-700 devolveu, é a base de toda etapa
- escreve: tests/atualizar-caracterizacao.test.py, tests/atualizar-caracterizacao/base.py
- possui: caracterizacao
- le: -
- contexto: D3 e o passo 1 do Como fazer
- prova: a base é o atualizar.py de 9c3af29, byte a byte; o teste passa contra o atual e reprova os três mutantes do D3
- verifica: python3 tests/atualizar-caracterizacao.test.py && git show 9c3af29:atualizar.py | cmp - tests/atualizar-caracterizacao/base.py
- executor: pleno
- decidir: código não lido: como levar o projeto a cada estado do ORDEM e a cada sinal que o sinais lê, e como o modo pacote reconhece um kit

### T-702 — O teste de arquitetura e as camadas [concluida]
- refs: AC-702
- depende: T-700
- motivo_depende: a suíte verde, que a T-700 devolveu, é a base de toda etapa
- escreve: tests/arquitetura.test.py, instalador/nucleo/__init__.py, instalador/borda/__init__.py, instalador/tela/__init__.py
- possui: arquitetura
- le: -
- contexto: D7 e D8
- prova: a árvore de hoje passa; a lista nasce com três arquivos datados de 04/12/2026; cada regra tem mutante que reprova, e a regra 2 um por tipo
- verifica: python3 tests/arquitetura.test.py
- executor: pleno
- decidir: portabilidade: como saber que um import é da biblioteca padrão no Python 3.8, que não tem o sys.stdlib_module_names (só a partir do 3.10)

### T-703 — O plano do kit diz a nova ordem [concluida]
- refs: AC-706
- depende: T-700
- motivo_depende: a suíte verde, que a T-700 devolveu, é a base de toda etapa
- escreve: docs/plans/031226-o-kit-dono-do-codigo.md
- possui: -
- le: -
- contexto: D9, os dois textos e onde cada um entra
- prova: as duas notas no lugar e o resto do arquivo igual
- verifica: grep -q "chegam antes, pela frente B" docs/plans/031226-o-kit-dono-do-codigo.md && python3 -c "import re,sys;t=re.sub(r'\s+',' ',open('docs/plans/031226-o-kit-dono-do-codigo.md').read());sys.exit(not ('regra 9; - ordem nova (04/12/2026, [041226-5]' in t and 'regra 9. Ordem nova (04/12/2026): a troca de nomes vem depois das frentes A e B' in t))"
- executor: mecanico

### T-704 — O kit e o git vão para a borda, com o kit da carga [concluida]
- refs: AC-703, AC-704, AC-705
- depende: T-701, T-702
- escreve: atualizar.py, instalador/borda/fonte.py, instalador/nucleo/caminhos.py, tests/fonte.test.py, tests/atualizar.test.py
- possui: -
- le: caracterizacao, arquitetura
- contexto: D1, D2, D4, D6 e a tabela Onde cada função mora
- prova: fonte.py e caminhos.py com os nomes da tabela; o usar do D2; um kit de pacote carregado depois de um clone; os nomes soltos reprovados pelo AST; o experimento do tests/atualizar.test.py com as camadas por cima do clone (D6); caracterização igual
- verifica: python3 tests/atualizar-caracterizacao.test.py && python3 tests/arquitetura.test.py && python3 tests/fonte.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py && python3 tests/instalar-acoes.test.py && python3 tests/remocao.test.py && python3 tests/remover.test.py
- executor: pleno
- decidir: código não lido: como o modo pacote (modo_git, _ler_pacote e o historico/) reconhece um kit, para montar o segundo kit do tests/fonte.test.py

### T-705 — A classificação vai para a borda, e a peça desligada para o núcleo [concluida]
- refs: AC-703, AC-705
- depende: T-704
- escreve: atualizar.py, instalador/borda/projeto.py, instalador/nucleo/estado.py, tests/projeto.test.py, tests/estado.test.py, tests/atualizar.test.py
- possui: -
- le: caracterizacao, arquitetura
- contexto: D1, D2, D4, D6 e a tabela Onde cada função mora; o molde: instalador/borda/fonte.py:1, tests/fonte.test.py:1 e atualizar.py:82-85
- prova: projeto.py e estado.py com os nomes da tabela; as checagens de sinais e desligada nos testes dos módulos; caracterização igual
- verifica: python3 tests/atualizar-caracterizacao.test.py && python3 tests/arquitetura.test.py && python3 tests/projeto.test.py && python3 tests/estado.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py
- executor: mecanico

### T-706 — A migração do pre-commit e das features vai para o núcleo e a borda [concluida]
- refs: AC-703
- depende: T-705
- escreve: atualizar.py, instalador/nucleo/pre_commit.py, instalador/nucleo/features.py, instalador/borda/migracao.py, tests/atualizar.test.py
- possui: -
- le: caracterizacao, arquitetura
- contexto: D1, D2, D4, D5, D6 e a tabela Onde cada função mora; o molde: instalador/borda/fonte.py:1, tests/fonte.test.py:1 e atualizar.py:82-85
- prova: os três módulos com os nomes da tabela; o atualizar-ajustes passa pelos nomes reexportados; caracterização igual
- verifica: python3 tests/atualizar-caracterizacao.test.py && python3 tests/arquitetura.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py
- executor: mecanico

### T-707 — O diagnóstico, a cópia e o backup vão para a borda [concluida]
- refs: AC-703
- depende: T-706
- escreve: atualizar.py, instalador/borda/diagnostico.py, instalador/nucleo/caminhos.py, tests/atualizar.test.py
- possui: -
- le: caracterizacao, arquitetura
- contexto: D1, D2, D4, D5, D6 e a tabela Onde cada função mora; o molde: instalador/borda/fonte.py:1, tests/fonte.test.py:1 e atualizar.py:82-85
- prova: diagnostico.py com os nomes da tabela e citadas em caminhos.py; caracterização igual
- verifica: python3 tests/atualizar-caracterizacao.test.py && python3 tests/arquitetura.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py
- executor: mecanico

### T-708 — As perguntas e o terminal vão para a tela [concluida]
- refs: AC-703, AC-705
- depende: T-707
- escreve: atualizar.py, instalador/tela/escolhas.py, tests/escolhas.test.py, tests/atualizar.test.py
- possui: -
- le: caracterizacao, arquitetura
- contexto: D1, D2, D4, D6 e a tabela Onde cada função mora; o molde: instalador/borda/fonte.py:1, tests/fonte.test.py:1 e atualizar.py:82-85
- prova: escolhas.py com os nomes da tabela; as checagens de escolhas_na_atualizacao e perguntar_sim_nao no tests/escolhas.test.py, com a troca feita no módulo; caracterização igual
- verifica: python3 tests/atualizar-caracterizacao.test.py && python3 tests/arquitetura.test.py && python3 tests/escolhas.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py
- executor: mecanico

### T-709 — A apresentação vai para a tela, e o roteiro do estado para o núcleo [concluida]
- refs: AC-703
- depende: T-708
- escreve: atualizar.py, instalador/tela/relatorio.py, instalador/nucleo/estado.py, tests/atualizar.test.py
- possui: -
- le: caracterizacao, arquitetura
- contexto: D1, D2, D4, D6 e a tabela Onde cada função mora; o molde: instalador/borda/fonte.py:1, tests/fonte.test.py:1 e atualizar.py:82-85
- prova: relatorio.py com os nomes da tabela e problema_de em estado.py; caracterização igual, no terminal também
- verifica: python3 tests/atualizar-caracterizacao.test.py && python3 tests/arquitetura.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py
- executor: mecanico

### T-710 — Os allows vão para o núcleo e para o settings da borda [concluida]
- refs: AC-703, AC-705
- depende: T-709
- escreve: atualizar.py, instalador/nucleo/allows.py, instalador/borda/settings.py, tests/settings.test.py, tests/atualizar.test.py
- possui: -
- le: caracterizacao, arquitetura
- contexto: D1, D2, D4, D5, D6 e a tabela Onde cada função mora; o molde: instalador/borda/fonte.py:1, tests/fonte.test.py:1 e atualizar.py:82-85
- prova: allows.py e settings.py com os nomes da tabela, ler_settings incluída; as checagens de allows_devidos no tests/settings.test.py; caracterização igual
- verifica: python3 tests/atualizar-caracterizacao.test.py && python3 tests/arquitetura.test.py && python3 tests/settings.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py
- executor: mecanico

### T-711 — O settings.json e os hooks vão para o núcleo e a borda, e a lista encolhe [concluida]
- refs: AC-703, AC-705
- depende: T-710
- escreve: atualizar.py, instalador/nucleo/hooks.py, instalador/borda/settings.py, tests/settings.test.py, tests/atualizar.test.py, tests/arquitetura.test.py
- possui: -
- le: caracterizacao
- contexto: D1, D2, D4, D5, D6, D7 e a tabela Onde cada função mora; o molde: instalador/borda/fonte.py:1, tests/fonte.test.py:1 e atualizar.py:82-85
- prova: hooks.py e settings.py com os nomes da tabela; as checagens de hooks_devidos e hooks_orfaos no tests/settings.test.py; o atualizar.py com até 600 linhas e fora da lista; nenhuma chamada direta de função movida no tests/atualizar.test.py
- verifica: python3 tests/atualizar-caracterizacao.test.py && python3 tests/arquitetura.test.py && python3 tests/settings.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py && test "$(wc -l < atualizar.py)" -le 600
- executor: mecanico

### T-712 — O CHANGELOG diz a frente B [concluida]
- refs: AC-707
- depende: T-711
- motivo_depende: a entrada descreve a frente inteira e entra depois da última mudança
- escreve: CHANGELOG.md
- possui: -
- le: caracterizacao
- contexto: D9, o texto da entrada, e a verificação 2 do AC-707
- prova: a entrada sob Não lançado; nenhuma doc fora de docs/plans cita o miolo movido
- verifica: grep -q "O atualizar em módulos (frente B)" CHANGELOG.md && python3 -c "import ast,re,subprocess as s,sys;n='|'.join(x.name for x in ast.parse(open('tests/atualizar-caracterizacao/base.py').read()).body if isinstance(x,ast.FunctionDef) and x.name not in ('main','aplicar','com_lacunas','kit_json_invalido'));p=re.compile(r'atualizar\.py:\d|\b(%s)\(|\batualizar\.(%s)\b'%(n,n));h=[(f,m.group(0)) for f in s.run(['git','ls-files','*.md'],capture_output=True,text=True).stdout.splitlines() if not f.startswith('docs/plans/') for m in p.finditer(open(f,encoding='utf-8').read())];print(h);sys.exit(bool(h))"
- executor: mecanico
```

## Conferência

> Juízes de nível 3, em paralelo, em 04/12/2026: o adversário, no sonnet, só com o diff do desenho, e o
> caçador de regressão, no haiku, num clone, com a suíte (`testar: 58 harnesses verdes`) e um protótipo
> do D2. Dos 18 achados, 12 foram aceitos e aplicados, 5 dispensados com o motivo e 1 já estava
> resolvido.

- **Aceitos, do adversário:** o módulo do kit e git se chama `fonte`, porque `historico` é função que a
  entrada reexporta (D2, D8); a caracterização ganha os cenários de trava, negação e allow do usuário,
  a máscara fechada e três mutantes que não dependem de onde o código mora (D3, AC-701); o AC-704 fala
  do kit carregado depois do outro, e o AST pega também o import por nome e o `__file__`; o AC-705
  confere os 146 rótulos, e o grep não depende do nome do módulo carregado; a regra 2 do núcleo vira
  lista do que pode, com um mutante por tipo, e as 14 funções do núcleo cabem nela (D7); o caso "onde
  mora" cobre as constantes (D6); o AC-706 confere cada texto logo depois da sua âncora.
- **Aceitos, do caçador:** o teste tem 1.251 linhas depois da T-700, e as faixas foram refeitas; o caso
  "onde mora" se conta pela saída, 68 checagens; o experimento de `tests/atualizar.test.py:723-728`
  passa a pôr as camadas por cima do clone na T-704, senão dá `ModuleNotFoundError: No module named
  'instalador.borda'` e quatro FALHA; o D1 diz os três ciclos; o AC-707 pega as 59 funções movidas,
  chamadas ou pelo módulo.
- **Dispensados, com o motivo:**
  - o ciclo entre diagnóstico e settings não existe: o `diagnosticar` chama `blob`, `desligada`,
    `executavel`, `historico`, `migravel_hook`, `pecas` e `sinais` (AST), e o caçador mediu 0 chamada
    a função que sai numa tarefa posterior;
  - o núcleo não precisa dos módulos do kit: as 14 funções dele não usam `copias`, `problemas`,
    `respostas` nem `versao`, nem disco nem tela (AST);
  - não há decisão escondida em tarefa mecânica: a T-706 move funções de topo inteiras
    (`listas_do_hook` em `atualizar.py:609-618`, `migracao_do_hook` em `:621-632` e `inserir_devs` em
    `:702-714`), e a troca da T-708 é de atributo (`tests/atualizar.test.py:1168-1180`), com o alvo
    dado no D6;
  - a T-711 não declara `le: arquitetura` porque escreve o arquivo dele, e o verificador reprova isso
    (`pecas/scripts/verificar-plano.sh:439`); ela depende da T-702 pela cadeia;
  - a contagem de commits do AC-703 (verificação 4) vale com um commit por tarefa, e o próprio juiz
    diz que não é furo.
- **Já resolvido:** o `cat` do AC-705, que passava sem os quatro testes de módulo, saiu com a troca
  do adversário: o comando novo abre cada arquivo e reprova sem ele.
- **Confirmado pelos juízes:** 1.389 linhas e 63 funções; 158 checagens e 24 usos diretos; os
  carregadores batem com o D4, sem falta nem sobra; os 63 nomes têm lugar na tabela; a ordem do D1
  não pede nome que sai depois; o protótipo do D2 passa no `instalar-acoes`, no `remocao`, no
  `remover`, no `atualizar-ajustes` e no `instalar`; só os três arquivos da lista passam de 600
  linhas; o `package.json` leva o `instalador/` inteiro, e o `testar.sh` acha os testes novos sozinho.
- **Fora dos juízes:** o limite do D2, com cargas intercaladas, que ninguém faz hoje.
- **Depois dos juízes e do ok:** a regra nova do kit, "o leve primeiro" (041226-6), chegou antes do
  push, e o grafo passou a segui-la (D10): três tarefas no pleno, cada uma com `decidir` no formato da
  regra, e nove no mecanico; o que era escolha sem dúvida ficou fixo no D3, no D6 e no D7. Simulada
  nas tarefas abertas, a regra não acusa nenhuma.

## Comunicados para a outra frente

- **04/12/2026, T-700: a suíte voltou ao verde, e há um contrato novo no `pecas/claude/settings.json` (corrigida em 05/12/2026).**
  O caso "comando que barra" do `tests/atualizar.test.py` não tira mais a fiação antiga da tag
  anterior: monta a de antes da 1.4.1 a partir do modelo atual, tirando o teste que confere a peça
  (`tests/atualizar.test.py:893-904`). Prova: depois do rebase em `23a05c3`, `sh testar.sh` dá
  `testar: 58 harnesses verdes`. O contrato: o caso depende das duas formas de comando do modelo,
  `[ -f "$CLAUDE_PROJECT_DIR/<peça>" ] || exit 0; …` na peça opcional e
  `[ -f "$CLAUDE_PROJECT_DIR/<peça>" ] || { …; exit 2; }; …` na trava. Se a frente A mudar essa forma,
  avise aqui: o caso acusa, e a frente B o ajusta.
- **05/12/2026, T-710: a `trava-escrita` deixou passar a escrita por `python3` no Bash num subagente (corrigida em 05/12/2026).**
  Na T-710, segundo o retorno da etapa 9, o `mecanico` gravou `instalador/nucleo/allows.py`,
  `instalador/borda/settings.py` e `tests/settings.test.py` por um script `python3` no Bash, e não pelo Edit
  ou pelo Write. A trava deixa esse caso passar de propósito (`pecas/claude/hooks/trava-escrita.py:12`:
  "`python3 - <<` que escreve: o destino fica dentro do código, e adivinhar daria falso positivo"). O diff
  ficou dentro do `escreve` da tarefa, mas a escrita não passou pela conferência de trecho do Edit nem deixou
  o registro de quem escreveu. Não bloqueia a frente B: o prompt da etapa passou a pedir Edit ou Write. A
  trava é da frente A, e fica com ela decidir se cobre esse caso. A cobertura é mais estreita do que parece:
  a redireção só conta quando o comando é `cat`, `echo`, `printf` ou heredoc (`pecas/claude/hooks/trava-escrita.py:137`,
  com `AUTORIA` em `:25`). Passam `python3 -c "open(...).write(...)"` e `python3 ... > arquivo`.
- **05/12/2026: os dois grafos usam os mesmos ids, e o medidor lê o id sem a feature (corrigida em 05/12/2026).**
  O `041226-6` tem T-701 a T-706 (`docs/plans/041226-6-o-leve-primeiro.md:224-285`), e esta frente tem T-700
  a T-712 (linhas 332-470 deste arquivo), com os commits das duas na mesma `desenv`
  (`git log --oneline origin/desenv --grep=T-701` mostra um commit de cada frente). O medidor casa o id só
  pelo número (`pecas/claude/medir-consumo.py:143`), e o id repetido atrapalha o grafo, que lê o id do título
  de cada tarefa (`pecas/claude/medir-consumo.py:797`).
  Os ids repetidos NÃO inflam o número de retrabalho: o medidor conta por arquivo, o fix que toca arquivo de
  feat ou refactor em até 14 dias (`pecas/claude/medir-consumo.py:751-782`), e ignora o id. Os 41,7% são do
  histórico inteiro, não da frente B. Não bloqueia a frente B. O medidor é da frente A, e fica com ela decidir
  entre separar por feature ou dar a cada frente a sua faixa de ids.
- **05/12/2026: o dono pede que o achado da outra frente venha para esta seção sem lembrete.**
  Achado que é da outra frente entra aqui na mesma etapa em que aparece, mesmo quando não bloqueia nem muda
  contrato. Hoje a regra (`pecas/spec/SKILL.md:130`) fala só do que bloqueia ou muda contrato, e o retorno da
  peça `etapa` (`pecas/claude/agents/etapa.md:52-57`: STATUS, FEITO, PROVA, DESVIOS, SUBIDAS e RESTA) não
  tem campo para esse achado. As duas peças são da frente A, e fica com ela escrever a regra.
- **05/12/2026, T-712: o condutor da sessão pesada é uma `etapa`, e a `etapa` não pode chamar outra (corrigida em 05/12/2026).**
  A regra 4 de "Conduzir a fase" (`pecas/spec/SKILL.md:147`) manda a condução a um subagente do tipo `etapa`,
  que "manda cada etapa num subagente `etapa` novo". A própria peça proíbe isso: "Chamar outra `etapa`,
  nunca" (`pecas/claude/agents/etapa.md:45`). Na etapa 11 desta frente, o condutor, aberto como `etapa`,
  seguiu a peça: rodou a T-712 ele mesmo, delegando ao `mecanico`, sem a `etapa` aninhada. Hoje, na `desenv`, o conflito é entre `pecas/spec/SKILL.md:147` (o condutor é do tipo `etapa`) e `pecas/claude/agents/etapa.md:45` (regra 13). Não bloqueia a
  frente B. As duas peças são da frente A, e fica com ela decidir entre um tipo próprio de condutor ou a
  exceção escrita na `etapa`.
- **05/12/2026: resposta ao "a 1.5.0 espera a frente B" (`docs/plans/041226-6-o-leve-primeiro.md`, cf69412).**
  As 13 tarefas da frente B estão `[concluida]` e na `desenv` até a107be1
  (`sh pecas/scripts/verificar-plano.sh docs/plans/041226-5-componentes-do-atualizar.md` dá
  `retomar: nada, todas concluidas`). Em a107be1, `sh testar.sh` dá `testar: 66 harnesses verdes`, exit 0, e o
  CI `testar` (run 47521527052) fecha verde nas três células: 3.12 ubuntu-24.04, 3.8 ubuntu-22.04 e 3.12
  macos-15. A frente B ainda não diz "a `desenv` atual pode sair": falta o fechamento deste plano, com a
  revisão por cláusula e o `## Execução`. Quando ele fechar, a resposta entra aqui.

- **05/12/2026: o CI não entra no fim da etapa, e a célula macOS ficou vermelha a fase inteira.**
  `pecas/spec/SKILL.md:128` manda dar push ao fim de cada etapa (`push origin HEAD:desenv`), mas não manda
  conferir o CI. Foi assim que a célula macOS ficou vermelha a fase inteira, de `37d109a` até a correção.
  Proposta para a frente A: no começo de cada etapa, conferir o CI do push anterior, e tratar vermelho como
  portão vermelho.
- **05/12/2026: a `desenv` atual pode sair (resposta ao "a 1.5.0 espera a frente B", cf69412).** A frente B
  fechou o 041226-5 em fceab7f: as 13 tarefas `[concluida]`, a revisão por cláusula e o `## Execução`.
  Em fceab7f, `sh testar.sh` dá `testar: 66 harnesses verdes`, exit 0, e o CI `testar` (run 47532025041)
  fecha verde nas três células: 3.12 ubuntu-24.04, 3.8 ubuntu-22.04 e 3.12 macos-15. Nenhuma etapa muda
  o comportamento do `atualizar.py`: a caracterização da T-701 prende a saída, e a saída presa tem um
  commit só. A célula macOS ficou vermelha de 37d109a a 8a38229 pelo teste, não pelo código: a correção
  mudou só o tempdir da caracterização. A frente B diz: a `desenv` atual pode sair na 1.5.0. Merge, tag e
  publicação são do dono.
- **05/12/2026: o `ligar-no-kit.py --help` grava o `.claude/` em vez de mostrar a ajuda.**
  O script só reconhece o `--conferir` (`manutencao/ligar-no-kit.py:167`), e qualquer outro argumento cai no
  modo que grava. No fechamento desta fase, um `--help` regravou o `.claude/agents/etapa.md` e o `pleno.md`
  locais, como registra a `## Execução`. Não bloqueia a frente B, porque o `.claude/` é local e fora do git. O
  script é da frente A, e fica com ela decidir entre tratar o `--help` ou recusar argumento desconhecido.

## Execução

- **Etapa 1:** T-700 → c00b05e.
- **Etapa 2:** T-701 → 0fe9b47, T-702 → 31ff131, T-703 → 37d109a.
- **Etapa 3:** T-704 → 53afd54. Cortada pelo limite de uso de 5 h (429) no meio da T-704, com o diff
  parcial só no `escreve` dela; retomada em 05/12/2026 na mesma etapa, e o diff entrou sem refazer.
- **Etapas 4 a 10:** T-705 → a8b657c, T-706 → 1e60747, T-707 → 580f872, T-708 → 9288387,
  T-709 → f83a064, T-710 → af0133e, T-711 → a8b6b6d. Nenhuma subida de degrau.
- **Etapa 11:** T-712 → 89fae0e.
- O `atualizar.py` foi de 1.389 linhas a 433 e saiu da lista datada do teto. O `sh testar.sh` foi de
  61 a 66 testes verdes (novos: fonte, projeto, estado, escolhas e settings).
- **Fechamento (05/12/2026), pelas decisões do dono:** 7269b89 (T-702, a regra 6: a borda não importa a
  tela, e a tela importa da borda só o `instalador.borda.fonte`, com mutantes), 93a89c7 (T-711, o import
  sem uso), 8674f9d (T-709, a docstring do `nucleo/estado` cita o `problema_de`), 2c3329a (o portão no
  CLAUDE.md), 2ded17e (T-712, o AC-707 e o D9), 8962ec4 (os comunicados corrigidos e o do CI),
  8608c9f (a DOCUMENTACAO 16B.11, as camadas do instalador) e 75e7457 (T-701, o AC-703, achado da
  revisão).
- **Spec:** o kit não tem `spec/`. O que a fase criou (as camadas, os módulos de cada uma, a regra de
  import, os testes que a seguram e o teto) entrou na DOCUMENTACAO, seção 16B.11, por decisão do dono.

### Desvios

- **Portão.** Rodou `sh testar.sh`, o que o CI roda nas três células, e não o
  `sh spec/_fontes/verificar-entrega.sh` que a skill e a peça `etapa` fixam: o kit não tem `spec/`, e o
  `pecas/scripts/verificar-entrega.sh` é o modelo dos projetos (sai 1 sem preencher). Não se preencheu
  nem se contornou. O dono confirmou, e a linha entrou no CLAUDE.md (2c3329a).
- **AC-707.** O plano mandava a entrada do CHANGELOG sob `## Em aberto`; a casa usa `## Não lançado`
  (docs/LEIA-ME.md:115 manda trocá-lo pelo `## vX.Y.Z` no lançamento), e nenhum script espera
  `## Em aberto`. A entrada ficou sob `## Não lançado`, e a correção do AC-707, do D9 e da prova da T-712
  foi decisão do dono (2ded17e).
- **CI macOS vermelho de 37d109a até 8a38229.** Só a célula 3.12/macos-15. O tempdir longo do macOS fazia
  o terminal abreviar o caminho com "…", e a máscara da caracterização não o pegava. A correção
  (8a38229, T-701) roda a caracterização num tempdir curto; com um TMPDIR longo, local, foram 18 falhas
  antes e 0 depois. O vermelho durou porque a etapa dá push e não confere o CI: o comunicado novo
  propõe a conferência à frente A.
- **AC-703.** A correção do macOS fez o teste da caracterização ter 2 commits, e a cláusula "o arquivo
  dela não muda depois da T-701" e a verificação 4 (`-eq 1`) ficaram falsas. A revisão achou; a cláusula
  passou a prender a saída presa (a pasta, 1 commit) e a exigir que o teste só mude por commit da T-701
  (75e7457).
- **Limite de uso na etapa 3**, acima.
- **O ligar-no-kit depois do rebase.** O rebase da etapa 3 sobre a frente A (041226-6) deixou o
  `.claude/` local atrás das fontes (`etapa.md` e `pleno.md`); refeito com
  `python3 manutencao/ligar-no-kit.py`. O mesmo no fechamento, depois do rebase sobre 5ecdf4f.
- **A etapa 11 rodada pelo condutor.** Com a sessão a 190k, a condução da etapa 11 e do fechamento foi a
  um subagente condutor do tipo `etapa`, que rodou a T-712 e o fechamento pelos workers, sem chamar
  outra `etapa` (regra 13 da peça). O conflito com a skill está nos comunicados.
- **Escrita pelo Bash.** Na etapa 9 o `mecanico` gravou os três arquivos de código por script Python no
  Bash, e a trava não pegou. O diff foi conferido dentro do `escreve`; dali em diante os prompts pedem
  Edit ou Write. Está nos comunicados.
- **Ids repetidos.** O 041226-6 da frente A usa T-701 a T-706, os mesmos ids desta fase, na mesma
  desenv. Não inflam o retrabalho, mas atrapalham o grafo (comunicados).

### Revisão por cláusula

Um `pleno`, dentro do teto de 20 turnos, sobre os AC-700 a AC-707 e o roteamento.

- **Importante, corrigido:** o AC-703 acima (75e7457).
- **Menores, registrados sem correção:**
  - AC-701: o `except OSError` do `maquina.json` (instalador/borda/projeto.py:24-27) não tem cenário
    na caracterização.
  - AC-702: a regra 2 só tem mutante de `os.path.isfile`; `from os.path import exists`, `import os as o`,
    `__import__` e `importlib` não têm, e o `importlib` não está em `IMPORTS_PROIBIDOS`
    (tests/arquitetura.test.py:44). Na regra 5, os padrões `frente [AB]`, `F\d` e `\d{6}-\d` do
    `CITA_PLANO` não têm mutante. O `Falta` que conta como falha (:411-423) não tem caso.
  - AC-703: o `ONDE_MORA` (tests/atualizar.test.py:1170-1175) só olha o topo do módulo, e o reexporte
    do D4 só tem prova indireta.
  - AC-704: dois `atualizar.py` de kits diferentes no mesmo processo só aparecem no instalar-acoes; o
    `fonte.usar(KIT)` (atualizar.py:89) não tem teste próprio; o AST de tests/fonte.test.py:122-130 não
    pega `def f(k=fonte.KIT)` nem `X = fonte.KIT` no topo, e o ramo `Attribute` (:128) não é exercido.
  - AC-705: a verificação 3 compara os rótulos em conjunto; uma checagem com a condição trocada e o
    rótulo mantido, ou um rótulo duplicado que passa a um, passaria.
  - Sem prova nova na revisão, rodados em 04/12/2026: o "com e sem tag" do AC-700 (manual) e a
    caracterização completa do AC-701.
- **Dispensado:** T-704 no `pleno` seria tarefa do leve (a decisão era fato de leitura). Sem prova de
  que o leve faria: o revisor o deu como fraco, e não conta.
- **Roteamento:** T-701 e T-704 pelo item "código não lido", T-702 pela portabilidade entre versões do
  Python. As outras tarefas foram do `mecanico`.

### Medição final (05/12/2026, `python3 pecas/claude/medir-consumo.py`, com o fechamento em curso)

- Histórico inteiro do worktree: 795 chamadas, US$ 39,69, 2 sessões.
- Esta fase (a sessão da condução, `--sessao f8f6f29c`): 627 chamadas, US$ 19,64. Por executor: `etapa`
  212 chamadas, US$ 7,75; `pleno` 89, US$ 4,27; `mecanico` 225, US$ 0,43; a principal 101, US$ 7,19.
  Delegação 83,9% das chamadas (meta 50%).
- Sinais: LOTE com 79,5% das respostas de uma ferramenta só, meta abaixo de 60% violada (`etapa`
  91,4%, `pleno` 79,8%, `mecanico` 75,1%); 28 erros, 16 deles negação do ambiente; retrabalho 41,7%
  (20/48), do histórico inteiro e não da frente B; custo por entrega US$ 0,83.
